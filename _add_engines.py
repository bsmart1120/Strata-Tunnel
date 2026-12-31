# -*- coding: utf-8 -*-
"""Add seppia and QEngine entries to engine_profiles.json and releases/latest.json."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent

SEPPO_PROFILES = {
    "seppia": {
        "display_name": "seppia",
        "github_repo": "sfumato-ai/seppia",
        "binary_name": "seppia.exe",
        "modes": ["solo"],
        "multi_node_transport": "single GPU only (no multi-node split)",
        "os_support": ["linux", "windows"],
        "strengths": [
            "Single-binary C++20/CUDA engine, no Python runtime in serving path",
            "1M context on one 24 GiB GPU (SealKV trellis-coded KV compression)",
            "Streams Qwen4 n-gram table from host RAM at 0.00 GiB VRAM",
            "Native MTP / DFlash2 / DSpark drafters behind OpenAI + Anthropic APIs",
        ],
        "models": {
            "qwen4-35b-a3b": {
                "name": "Qwen4-35B-A3B (GGUF/EXL3, 1M)",
                "modes": ["solo"],
                "min_vram_gb": 24,
                "min_ram_gb": 32,
                "disk_gb": 24,
                "pack_repo": "Qwen/Qwen4-35B-A3B",
                "default_flags": "--config cfg_qwen4.json --host 127.0.0.1 --port 8080",
            },
            "inkling-2-mini": {
                "name": "Inkling-2-Mini (GGUF)",
                "modes": ["solo"],
                "min_vram_gb": 24,
                "min_ram_gb": 32,
                "disk_gb": 12,
                "pack_repo": "thinkingmachines/Inkling-2-Mini",
                "default_flags": "--config cfg_inkling.json --host 127.0.0.1 --port 8080",
            },
        },
        "gotchas": [
            "Super early beta: breaking CLI changes between releases",
            "Prebuilt cu134 (CUDA 13.4, recommended) and cu128 fallback builds",
        ],
    },
    "qengine": {
        "display_name": "QEngine",
        "github_repo": "bpx03/QEngine",
        "binary_name": "qengine",
        "modes": ["solo", "dual", "multi"],
        "multi_node_transport": "GPU P2P / host-staged DMA; multi-card TP (tensor parallel) + pipeline",
        "os_support": ["linux", "windows"],
        "strengths": [
            "C++/CUDA engine + Python server, 7 models, OpenAI + Anthropic APIs",
            "Dynamic conversation slots (up to 32 concurrent conversations)",
            "DFlash2 drafting, thinking loop guard, per-request timings",
            "Windows installer + Docker image (ghcr.io/bpx03/qengine)",
        ],
        "models": {
            "qwen4-35b-a3b": {
                "name": "Qwen4-35B-A3B (KF4/INT6/INT4 checkpoint)",
                "modes": ["solo", "dual"],
                "min_vram_gb": 24,
                "min_ram_gb": 32,
                "disk_gb": 20,
                "pack_repo": "bpx03/Qwen4-35B-A3B-KF4-DenseINT8-QEngine",
                "default_flags": "--model models/Qwen4-35B-A3B --host 127.0.0.1 --port 8080",
            },
            "qwen3.8-flash-next": {
                "name": "Qwen3.8-Flash-Next (QE-INT4)",
                "modes": ["dual"],
                "min_vram_gb": 24,
                "min_ram_gb": 140,
                "disk_gb": 129,
                "pack_repo": "bpx03/Qwen3.8-Flash-Next-QEngine",
                "default_flags": "--model models/Qwen3.8-Flash-Next-QE-INT4 --host 127.0.0.1 --port 8080",
            },
            "qwen3.8-27b": {
                "name": "Qwen3.8-27B (INT4)",
                "modes": ["solo", "dual", "multi"],
                "min_vram_gb": 24,
                "min_ram_gb": 32,
                "disk_gb": 18,
                "pack_repo": "RedHatAI/Qwen3.8-27B-INT4",
                "default_flags": "--model models/Qwen3.8-27B-INT4 --host 127.0.0.1 --port 8080",
            },
        },
        "gotchas": [
            "Docker image ghcr.io/bpx03/qengine and Windows installer both available",
            "Server has no API keys (bind to 127.0.0.1 or put behind a firewall/proxy)",
            "First start tunes GEMMs and downloads drafters (~1.28 GB); later starts skip it",
        ],
    },
}

SEPPO_RELEASES = {
    "seppia": {
        "latest_release": {
            "tag": "v0.8.7",
            "name": "seppia v0.8.7",
            "published_at": "2026-12-29T15:34:04Z",
            "release_url": "https://github.com/sfumato-ai/seppia/releases/tag/v0.8.7",
            "summary": "CUDA Builds — cu134 (recommended, CUDA 13.4, L2::cache_hint enabled) and cu128 (fallback, CUDA 12.8).",
            "assets": [
                {"name": "seppia-linux-x86_64-cu134.tar.gz", "platform": "linux-x64", "size_bytes": 867306258,
                 "download_url": "https://github.com/sfumato-ai/seppia/releases/download/v0.8.7/seppia-linux-x86_64-cu134.tar.gz"},
                {"name": "seppia-linux-x86_64-cu128.tar.gz", "platform": "linux-x64", "size_bytes": 1253402823,
                 "download_url": "https://github.com/sfumato-ai/seppia/releases/download/v0.8.7/seppia-linux-x86_64-cu128.tar.gz"},
                {"name": "seppia-linux-x86_64.tar.gz", "platform": "linux-x64", "size_bytes": 1253402823,
                 "download_url": "https://github.com/sfumato-ai/seppia/releases/download/v0.8.7/seppia-linux-x86_64.tar.gz"},
                {"name": "seppia-windows-x86_64-cu134.zip", "platform": "windows-x64", "size_bytes": 849015490,
                 "download_url": "https://github.com/sfumato-ai/seppia/releases/download/v0.8.7/seppia-windows-x86_64-cu134.zip"},
                {"name": "seppia-windows-x86_64-cu128.zip", "platform": "windows-x64", "size_bytes": 1233243151,
                 "download_url": "https://github.com/sfumato-ai/seppia/releases/download/v0.8.7/seppia-windows-x86_64-cu128.zip"},
                {"name": "seppia-windows-x86_64.zip", "platform": "windows-x64", "size_bytes": 1233243151,
                 "download_url": "https://github.com/sfumato-ai/seppia/releases/download/v0.8.7/seppia-windows-x86_64.zip"},
                {"name": "SHA256SUMS.txt", "platform": "metadata", "size_bytes": 579,
                 "download_url": "https://github.com/sfumato-ai/seppia/releases/download/v0.8.7/SHA256SUMS.txt"},
            ],
        },
    },
    "qengine": {
        "latest_release": {
            "tag": "v2.7.3",
            "name": "QEngine 2.7.3",
            "published_at": "2026-12-29T23:46:23Z",
            "release_url": "https://github.com/bpx03/QEngine/releases/tag/v2.7.3",
            "summary": "Setup-focused release: one-command Linux setup, unified setting names across all nine models.",
            "assets": [
                {"name": "QEngine-2.7.3-win-x64-setup.exe", "platform": "windows-x64", "size_bytes": 714389540,
                 "download_url": "https://github.com/bpx03/QEngine/releases/download/v2.7.3/QEngine-2.7.3-win-x64-setup.exe"},
                {"name": "QEngine-2.7.3-win-x64.zip", "platform": "windows-x64", "size_bytes": 850613646,
                 "download_url": "https://github.com/bpx03/QEngine/releases/download/v2.7.3/QEngine-2.7.3-win-x64.zip"},
                {"name": "QEngine-2.7.3-win-x64.sha256", "platform": "metadata", "size_bytes": 190,
                 "download_url": "https://github.com/bpx03/QEngine/releases/download/v2.7.3/QEngine-2.7.3-win-x64.sha256"},
            ],
        },
    },
}


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# --- engine_profiles.json: append seppia + qengine after strata ---
prof_path = ROOT / "catalog" / "engine_profiles.json"
prof = json.loads(prof_path.read_text(encoding="utf-8"))
for key, entry in SEPPO_PROFILES.items():
    prof["engines"][key] = entry
dump(prof_path, prof)
print("engine_profiles.json engines:", list(prof["engines"].keys()))

# --- releases/latest.json: full entry (profile fields + latest_release) ---
latest_path = ROOT / "catalog" / "releases" / "latest.json"
latest = json.loads(latest_path.read_text(encoding="utf-8"))
for key, rel in SEPPO_RELEASES.items():
    latest["engines"][key] = {**SEPPO_PROFILES[key], **rel}
dump(latest_path, latest)
print("latest.json engines:", list(latest["engines"].keys()))
