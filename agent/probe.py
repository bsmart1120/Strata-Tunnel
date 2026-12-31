#!/usr/bin/env python3
"""
Deterministic hardware, installed-engine, and live-AI detector for Strata-Tunnel v2.
Outputs compact JSON designed for small local LLMs (35B-A3B+).
Zero external dependencies (Python 3.9+ stdlib only).
"""

import argparse
import json
import os
import pathlib
import platform
import re
import shutil
import socket
import subprocess
import sys
from typing import Any


def run_cmd(cmd: list[str], timeout: int = 12) -> tuple[int, str, str]:
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except Exception as e:
        return 1, "", str(e)


def parse_nvidia_smi(out: str) -> list[dict[str, Any]]:
    gpus = []
    for ln in out.splitlines():
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) < 4:
            continue
        try:
            gpus.append({
                "name": parts[0],
                "vram_used_mib": int(float(parts[1])),
                "vram_total_mib": int(float(parts[2])),
                "compute_cap": parts[3],
            })
        except ValueError:
            continue
    return gpus


def check_port(port: int, host: str = "127.0.0.1") -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.6):
            return True
    except OSError:
        return False


def detect_installed_local(install_dir: pathlib.Path) -> dict[str, str]:
    found: dict[str, str] = {}
    if not install_dir.exists():
        return found
    for entry in sorted(install_dir.iterdir()):
        low = entry.name.lower()
        for eng in ("basalt", "maya", "strata", "seppia", "qengine"):
            if low.startswith(eng):
                m = re.search(r"v?\d+\.\d+\.\d+", entry.name)
                found[eng] = m.group(0) if m else entry.name
    return found


def probe_local(install_dir: str) -> dict[str, Any]:
    os_name = "windows" if platform.system().lower().startswith("win") else "linux"
    mach = platform.machine().lower()
    arch = "arm64" if ("arm" in mach or "aarch64" in mach) else "x64"

    rc, out, _ = run_cmd([
        "nvidia-smi",
        "--query-gpu=name,memory.used,memory.total,compute_cap",
        "--format=csv,noheader,nounits",
    ])
    gpus = parse_nvidia_smi(out) if rc == 0 else []

    ram_total_gb = 0.0
    ram_avail_gb = 0.0
    if os_name == "windows":
        rc_r, out_r, _ = run_cmd([
            "powershell", "-NoProfile", "-Command",
            "$o=Get-CimInstance Win32_OperatingSystem; Write-Output \"$($o.TotalVisibleMemorySize),$($o.FreePhysicalMemory)\""
        ])
        if rc_r == 0 and "," in out_r:
            try:
                t_kb, f_kb = [float(x) for x in out_r.splitlines()[-1].split(",")]
                ram_total_gb = round(t_kb / 1024 / 1024, 1)
                ram_avail_gb = round(f_kb / 1024 / 1024, 1)
            except ValueError:
                pass
    else:
        try:
            mem = pathlib.Path("/proc/meminfo").read_text(encoding="utf-8")
            mt = re.search(r"MemTotal:\s+(\d+)", mem)
            ma = re.search(r"MemAvailable:\s+(\d+)", mem)
            if mt:
                ram_total_gb = round(int(mt.group(1)) / 1024 / 1024, 1)
            if ma:
                ram_avail_gb = round(int(ma.group(1)) / 1024 / 1024, 1)
        except OSError:
            pass

    target_path = pathlib.Path(install_dir) if install_dir else pathlib.Path.cwd()
    disk_probe = target_path if target_path.exists() else target_path.parent
    disk_free_gb = 0.0
    try:
        usage = shutil.disk_usage(str(disk_probe if disk_probe.exists() else pathlib.Path.cwd()))
        disk_free_gb = round(usage.free / (1024 ** 3), 1)
    except OSError:
        pass

    ports_up = [p for p in (8080, 18080, 8090, 50052) if check_port(p)]
    max_vram_used = max((g["vram_used_mib"] for g in gpus), default=0)
    live_running = (max_vram_used >= 1500) or (8080 in ports_up) or (18080 in ports_up)

    return {
        "host": "local",
        "reachable": True,
        "os": os_name,
        "arch": arch,
        "platform_key": f"{os_name}-{arch}",
        "gpus": gpus,
        "total_vram_gb": round(sum(g["vram_total_mib"] for g in gpus) / 1024.0, 1),
        "ram_total_gb": ram_total_gb,
        "ram_avail_gb": ram_avail_gb,
        "disk_free_gb": disk_free_gb,
        "installed_engines": detect_installed_local(target_path),
        "live_ai_running": live_running,
        "live_ai_evidence": {
            "max_vram_used_mib": max_vram_used,
            "listening_ports": ports_up,
        },
    }


def probe_ssh(host: str, install_dir: str) -> dict[str, Any]:
    idir = install_dir or "/mnt/nvme4/engines"
    remote_py = f"""
import json, os, pathlib, platform, re, shutil, socket, subprocess
def r(cmd):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=8)
        return p.returncode, p.stdout.strip()
    except Exception:
        return 1, ''
rc, out = r(['nvidia-smi', '--query-gpu=name,memory.used,memory.total,compute_cap', '--format=csv,noheader,nounits'])
gpus = []
if rc == 0:
    for ln in out.splitlines():
        ps = [x.strip() for x in ln.split(',')]
        if len(ps) >= 4:
            gpus.append({{'name': ps[0], 'vram_used_mib': int(float(ps[1])), 'vram_total_mib': int(float(ps[2])), 'compute_cap': ps[3]}})
mem = pathlib.Path('/proc/meminfo').read_text() if os.path.exists('/proc/meminfo') else ''
mt = re.search(r'MemTotal:\\s+(\\d+)', mem)
ma = re.search(r'MemAvailable:\\s+(\\d+)', mem)
ram_t = round(int(mt.group(1))/1024/1024, 1) if mt else 0.0
ram_a = round(int(ma.group(1))/1024/1024, 1) if ma else 0.0
pdir = pathlib.Path({idir!r})
dcheck = pdir if pdir.exists() else pathlib.Path('/')
dfree = round(shutil.disk_usage(str(dcheck)).free / (1024**3), 1)
found = {{}}
if pdir.exists():
    for e in sorted(pdir.iterdir()):
        low = e.name.lower()
        for eng in ('basalt', 'maya', 'strata'):
            if low.startswith(eng):
                m = re.search(r'v?\\d+\\.\\d+\\.\\d+', e.name)
                found[eng] = m.group(0) if m else e.name
ports = []
for pt in (8080, 8090, 50052):
    try:
        with socket.create_connection(('127.0.0.1', pt), timeout=0.4):
            ports.append(pt)
    except OSError:
        pass
max_v = max((g['vram_used_mib'] for g in gpus), default=0)
mach = platform.machine().lower()
arch = 'arm64' if ('arm' in mach or 'aarch64' in mach) else 'x64'
print(json.dumps({{
    'host': {host!r},
    'reachable': True,
    'os': 'linux',
    'arch': arch,
    'platform_key': 'linux-' + arch,
    'gpus': gpus,
    'total_vram_gb': round(sum(g['vram_total_mib'] for g in gpus)/1024.0, 1),
    'ram_total_gb': ram_t,
    'ram_avail_gb': ram_a,
    'disk_free_gb': dfree,
    'installed_engines': found,
    'live_ai_running': (max_v >= 1500) or (8080 in ports),
    'live_ai_evidence': {{'max_vram_used_mib': max_v, 'listening_ports': ports}}
}}))
"""
    rc, out, err = run_cmd([
        "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", host,
        "python3", "-c", remote_py,
    ], timeout=15)
    if rc != 0 or not out:
        return {"host": host, "reachable": False, "error": err or f"ssh exit {rc}"}
    try:
        return json.loads(out.splitlines()[-1])
    except Exception as e:
        return {"host": host, "reachable": False, "error": f"parse error: {e}"}


def main() -> int:
    ap = argparse.ArgumentParser(description="Probe local/SSH nodes for Strata-Tunnel AI agent.")
    ap.add_argument("--hosts", default="local", help="Comma-separated hosts, e.g. local or 5070,3060")
    ap.add_argument("--install-dir", default="", help="Engine directory to check for installed versions & free disk")
    ap.add_argument("--out", default="", help="Optional path to write JSON probe output")
    args = ap.parse_args()

    hosts = [h.strip() for h in args.hosts.split(",") if h.strip()]
    nodes = []
    for h in hosts:
        if h == "local":
            nodes.append(probe_local(args.install_dir))
        else:
            nodes.append(probe_ssh(h, args.install_dir))

    reachable = [n for n in nodes if n.get("reachable")]
    any_live = any(n.get("live_ai_running") for n in reachable)
    total_vram = round(sum(n.get("total_vram_gb", 0.0) for n in reachable), 1)
    max_ram = max((n.get("ram_total_gb", 0.0) for n in reachable), default=0.0)

    result = {
        "schema_version": 2,
        "node_count": len(reachable),
        "cluster_total_vram_gb": total_vram,
        "cluster_max_ram_gb": max_ram,
        "any_live_ai_running": any_live,
        "recommended_cutover_policy": "sidecar_staged_cutover" if any_live else "direct_deploy",
        "nodes": nodes,
    }
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        pathlib.Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
