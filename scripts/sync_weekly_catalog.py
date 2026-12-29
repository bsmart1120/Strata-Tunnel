#!/usr/bin/env python3
"""
Weekly catalog sync script for Strata-Tunnel (AI-Native v2).
Fetches the latest GitHub Releases for Basalt, Project Maya, and Strata,
merges them with catalog/engine_profiles.json, and writes catalog/releases/latest.json.
Zero external dependencies (Python 3.9+ stdlib only).
"""

import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROFILES_PATH = ROOT / "catalog" / "engine_profiles.json"
RELEASES_DIR = ROOT / "catalog" / "releases"
LATEST_PATH = RELEASES_DIR / "latest.json"


def gh_get_latest_release(repo: str, token: str = "") -> dict[str, Any]:
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    headers = {
        "User-Agent": "Strata-Tunnel-Catalog-Sync/2.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}: {e.reason}", "repo": repo}
    except Exception as e:
        return {"error": str(e), "repo": repo}

    assets = []
    for a in data.get("assets", []):
        name = a.get("name", "")
        low = name.lower()
        platform = "other"
        if "linux" in low and ("x64" in low or "x86_64" in low or "amd64" in low):
            platform = "linux-x64"
        elif "linux" in low and ("arm64" in low or "aarch64" in low):
            platform = "linux-arm64"
        elif ("win" in low or "windows" in low) and ("x64" in low or "x86_64" in low or "amd64" in low):
            platform = "windows-x64"
        elif ("win" in low or "windows" in low) and ("arm64" in low or "aarch64" in low):
            platform = "windows-arm64"
        elif low.endswith((".json", ".sha256", ".minisig", ".txt")):
            platform = "metadata"
        assets.append({
            "name": name,
            "platform": platform,
            "size_bytes": a.get("size", 0),
            "download_url": a.get("browser_download_url", ""),
        })

    body_lines = [ln.strip() for ln in (data.get("body") or "").splitlines() if ln.strip()]
    summary = " ".join(body_lines[:3])[:360]

    return {
        "tag": data.get("tag_name", "unknown"),
        "name": data.get("name", ""),
        "published_at": data.get("published_at", ""),
        "release_url": data.get("html_url", f"https://github.com/{repo}/releases"),
        "summary": summary,
        "assets": assets,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync weekly Basalt/Maya/Strata release catalog.")
    ap.add_argument("--snapshot", action="store_true", help="Also write catalog/releases/YYYY-Www.json")
    ap.add_argument("--dry-run", action="store_true", help="Print JSON to stdout without writing files")
    args = ap.parse_args()

    profiles = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    now = dt.datetime.now(dt.timezone.utc)
    iso_year, iso_week, _ = now.isocalendar()
    week_id = f"{iso_year}-W{iso_week:02d}"

    catalog: dict[str, Any] = {
        "schema_version": 2,
        "catalog_id": week_id,
        "generated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_repo": "https://github.com/dongzn2017/Strata-Tunnel",
        "engines": {},
    }

    errors = []
    for key, meta in profiles["engines"].items():
        repo = meta["github_repo"]
        rel = gh_get_latest_release(repo, token=token)
        if "error" in rel:
            errors.append(f"{key} ({repo}): {rel['error']}")
        merged = dict(meta)
        merged["latest_release"] = rel
        catalog["engines"][key] = merged

    payload = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    if args.dry_run:
        print(payload)
        return 1 if errors else 0

    RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    LATEST_PATH.write_text(payload, encoding="utf-8")
    if args.snapshot:
        snap_path = RELEASES_DIR / f"{week_id}.json"
        snap_path.write_text(payload, encoding="utf-8")

    summary_out = {
        "ok": len(errors) == 0,
        "catalog_id": week_id,
        "latest_path": str(LATEST_PATH),
        "versions": {k: v["latest_release"].get("tag", "ERR") for k, v in catalog["engines"].items()},
        "errors": errors,
    }
    print(json.dumps(summary_out, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
