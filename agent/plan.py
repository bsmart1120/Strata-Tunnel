#!/usr/bin/env python3
"""
Deterministic deployment planner for Strata-Tunnel v2.
Reads catalog/releases/latest.json + probe JSON (or manual hardware flags)
and emits a strict deployment plan JSON with automatic Sidecar Cutover detection.
Zero external dependencies (Python 3.9+ stdlib only).
"""

import argparse
import json
import pathlib
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "catalog" / "releases" / "latest.json"


def pick_asset(engine_obj: dict[str, Any], platform_key: str) -> dict[str, Any]:
    assets = engine_obj.get("latest_release", {}).get("assets", [])
    for a in assets:
        if a.get("platform") == platform_key:
            return a
    for a in assets:
        if a.get("platform") != "metadata":
            return a
    return {"name": "source-or-manual", "platform": platform_key, "size_bytes": 0, "download_url": engine_obj.get("latest_release", {}).get("release_url", "")}


def score_candidate(eng_key: str, eng_obj: dict[str, Any], model_key: str, mode: str, vram_gb: float, ram_gb: float, sm_blackwell: bool) -> dict[str, Any]:
    models = eng_obj.get("models", {})
    m = models.get(model_key)
    if not m:
        return {"eligible": False, "reason": f"model '{model_key}' not listed under {eng_key}"}
    if mode not in m.get("modes", []):
        return {"eligible": False, "reason": f"mode '{mode}' not supported for {eng_key}/{model_key}"}
    v_ok = vram_gb >= m["min_vram_gb"] * 0.92
    r_ok = ram_gb >= m["min_ram_gb"] * 0.90
    if not (v_ok and r_ok):
        return {
            "eligible": False,
            "reason": f"needs >= {m['min_vram_gb']}GB VRAM & >= {m['min_ram_gb']}GB RAM (have {vram_gb}GB / {ram_gb}GB)",
        }

    score = 50
    if eng_key == "basalt" and mode == "solo":
        score += 30
    if eng_key == "basalt" and sm_blackwell:
        score += 15
    if eng_key == "maya" and model_key == "deepseek-v4.1-flash":
        score += 35
    if eng_key == "strata" and mode in ("dual", "multi"):
        score += 15
    if eng_key == "seppia" and mode == "solo":
        score += 20
    if eng_key == "qengine" and mode in ("dual", "multi"):
        score += 15
    return {"eligible": True, "score": score, "model_spec": m}


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate deterministic deployment plan for local AI agent.")
    ap.add_argument("--probe", default="", help="Path to probe.json produced by agent/probe.py")
    ap.add_argument("--mode", required=True, choices=["solo", "dual", "multi"], help="Target deployment topology")
    ap.add_argument("--model", default="mistral-5-nano", help="Model id (e.g. mistral-5-nano, qwen4-35b-a3b, hy4.1-flash, deepseek-v4.1-flash)")
    ap.add_argument("--engine", default="auto", choices=["auto", "basalt", "maya", "strata", "seppia", "qengine"], help="Engine choice or auto")
    ap.add_argument("--install-dir", default="", help="Target install base directory")
    # Manual fallback flags when probe.py cannot run
    ap.add_argument("--os", default="linux", choices=["linux", "windows"], help="Target OS (manual fallback)")
    ap.add_argument("--arch", default="x64", choices=["x64", "arm64"], help="Target arch (manual fallback)")
    ap.add_argument("--vram-gb", type=float, default=12.0, help="Total GPU VRAM GB (manual fallback)")
    ap.add_argument("--ram-gb", type=float, default=64.0, help="Host RAM GB (manual fallback)")
    ap.add_argument("--live-ai", action="store_true", help="Set if local AI is currently running on target GPU")
    ap.add_argument("--out", default="", help="Optional output path for plan.json")
    args = ap.parse_args()

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    engines = catalog["engines"]

    installed_map: dict[str, str] = {}
    sm_blackwell = False
    target_host = "local"
    if args.probe:
        pdata = json.loads(pathlib.Path(args.probe).read_text(encoding="utf-8"))
        nodes = [n for n in pdata.get("nodes", []) if n.get("reachable")]
        primary = nodes[0] if nodes else {}
        target_host = primary.get("host", "local")
        target_os = primary.get("os", args.os)
        target_arch = primary.get("arch", args.arch)
        vram_gb = pdata.get("cluster_total_vram_gb", args.vram_gb) if args.mode != "solo" else primary.get("total_vram_gb", args.vram_gb)
        ram_gb = primary.get("ram_total_gb", args.ram_gb)
        live_ai = bool(pdata.get("any_live_ai_running", args.live_ai))
        for n in nodes:
            installed_map.update(n.get("installed_engines", {}))
            for g in n.get("gpus", []):
                if str(g.get("compute_cap", "")).startswith("12."):
                    sm_blackwell = True
    else:
        target_os = args.os
        target_arch = args.arch
        vram_gb = args.vram_gb
        ram_gb = args.ram_gb
        live_ai = args.live_ai

    platform_key = f"{target_os}-{target_arch}"
    install_dir = args.install_dir or ("/mnt/nvme4/engines" if target_os == "linux" else "C:\\AI\\engines")

    # Build version diff across all 3 engines
    version_matrix = {}
    for k, eobj in engines.items():
        latest_tag = eobj.get("latest_release", {}).get("tag", "unknown")
        inst_ver = installed_map.get(k, "not_installed")
        version_matrix[k] = {
            "display_name": eobj["display_name"],
            "installed": inst_ver,
            "latest": latest_tag,
            "upgrade_available": (inst_ver != latest_tag),
            "published_at": eobj.get("latest_release", {}).get("published_at", ""),
        }

    # Evaluate candidates
    candidates = []
    search_keys = [args.engine] if args.engine != "auto" else ["basalt", "maya", "strata", "seppia", "qengine"]
    for k in search_keys:
        ev = score_candidate(k, engines[k], args.model, args.mode, vram_gb, ram_gb, sm_blackwell)
        candidates.append({"engine": k, **ev})

    eligible = sorted([c for c in candidates if c.get("eligible")], key=lambda x: x["score"], reverse=True)
    if not eligible:
        out = {
            "ok": False,
            "catalog_id": catalog["catalog_id"],
            "error": "No eligible engine fits the requested model/mode/hardware.",
            "candidates": candidates,
            "version_matrix": version_matrix,
        }
        txt = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            pathlib.Path(args.out).write_text(txt, encoding="utf-8")
        print(txt)
        return 1

    best = eligible[0]
    eng_key = best["engine"]
    eng_obj = engines[eng_key]
    model_spec = best["model_spec"]
    latest_tag = eng_obj["latest_release"]["tag"]
    asset = pick_asset(eng_obj, platform_key)

    strategy = "sidecar_staged_cutover" if live_ai else "direct_deploy"
    sep = "/" if target_os == "linux" else "\\"
    sidecar_dir = f"{install_dir}{sep}.sidecar{sep}{eng_key}-{latest_tag}"
    final_dir = f"{install_dir}{sep}{eng_key}-{latest_tag}"
    staging_dir = sidecar_dir if live_ai else final_dir

    plan = {
        "ok": True,
        "schema_version": 2,
        "catalog_id": catalog["catalog_id"],
        "target_host": target_host,
        "target_platform": platform_key,
        "mode": args.mode,
        "model_id": args.model,
        "model_name": model_spec["name"],
        "selected_engine": eng_key,
        "selected_version": latest_tag,
        "installed_version": installed_map.get(eng_key, "not_installed"),
        "deployment_strategy": strategy,
        "do_not_kill_running_ai": live_ai,
        "install_dir": install_dir,
        "staging_dir": staging_dir,
        "final_dir": final_dir,
        "asset": asset,
        "pack_repo": model_spec["pack_repo"],
        "estimated_model_disk_gb": model_spec["disk_gb"],
        "default_flags": model_spec["default_flags"],
        "gotchas": eng_obj.get("gotchas", []),
        "version_matrix": version_matrix,
        "user_summary_bullets": [
            f"Selected engine: {eng_obj['display_name']} {latest_tag} (installed: {installed_map.get(eng_key, 'none')})",
            f"Model & mode: {model_spec['name']} ({args.mode}, platform {platform_key})",
            f"Strategy: {'SIDECAR STAGED CUTOVER (will NOT kill currently running AI; stages into ' + sidecar_dir + ' and generates atomic cutover script)' if live_ai else 'DIRECT DEPLOY into ' + final_dir}",
            f"Next step: ask user to confirm staging, then run `python agent/stage.py --plan <plan.json>`",
        ],
    }

    txt = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        pathlib.Path(args.out).write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
