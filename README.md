# Strata-Tunnel v2 (AI-Native Deployment Protocol)

> **This repository is designed for AI Agents, not humans.**
> Humans do not need to read long manuals here. Point your local AI (e.g. **Qwen4-35B-A3B**, **Mistral 5 Nano**, **Muse 30B**, or any coding agent) at **`AGENTS.md`** and tell it what you want to deploy.

## What This Repo Does
- Publishes a weekly machine-readable release catalog (`catalog/releases/latest.json`) tracking the latest verified releases of the **Three Major Local Inference Engines**: **Basalt**, **Project Maya**, and **Strata**.
- Provides 3 zero-dependency JSON CLI tools (`agent/probe.py`, `agent/plan.py`, `agent/stage.py`) so even a **35B-A3B local model** can reliably inspect your hardware, compare versions, recommend solo/dual/multi-node setups, and **stage updates into an isolated sidecar directory without killing itself while running**.

## Weekly Catalog Update (Maintainer)
```bash
python scripts/sync_weekly_catalog.py --snapshot
```

## Quick Verification
```bash
python -m unittest discover -s tests -v
```
