# Strata-Tunnel v2 — AI Agent Protocol

> **Audience**: Local & cloud coding agents (minimum target: **Qwen4-35B-A3B**).
> **Purpose**: Pure AI ↔ Repo deployment protocol for the 3 major local LLM engines (**Basalt**, **Project Maya**, **Strata**).
> **Golden Rule**: Do NOT guess engine versions, URLs, or VRAM math. Always use `catalog/releases/latest.json` and the 3 JSON CLI tools in `agent/`.

## Repository Map (Only 4 Things You Need)
1. `catalog/releases/latest.json` — Weekly verified latest versions of **Basalt**, **Project Maya**, and **Strata** (download URLs, supported models, VRAM/RAM requirements, flags, gotchas).
2. `agent/probe.py` — Detects OS, GPUs, VRAM, RAM, disk, installed engine versions, and **whether a live AI is currently running on the GPU**.
3. `agent/plan.py` — Computes version diff, best engine, hardware fit, and chooses `sidecar_staged_cutover` vs `direct_deploy`.
4. `agent/stage.py` — Stages the new engine into an isolated sidecar folder **without killing the running AI**, and generates an atomic `cutover.sh` / `cutover.cmd` with auto-rollback.

---

## Mandatory 5-Step State Machine

Follow these 5 steps in exact order. Output concise, structured answers to the user.

### Step 1 — PROBE (Discover User Hardware & Running AI)
- **If you have shell access**: ask the user which host(s) to target (`local` or SSH host names) and install directory, then run:
  ```bash
  python agent/probe.py --hosts <hosts> --install-dir <path> --out .sidecar/probe.json
  ```
- **If you do NOT have shell access**: ask the user ONLY these 4 short questions:
  1. Your machine(s): OS, GPU model + VRAM, RAM?
  2. Target topology: `solo` (1 GPU), `dual` (2 GPUs/PCs), or `multi`?
  3. Current engine & version installed (if any), and target install path?
  4. Is a local AI currently running on the target GPU right now?

### Step 2 — PLAN (Compare Against Weekly Catalog)
- Read `catalog/releases/latest.json` (`catalog_id` + `engines.{basalt,maya,strata}.latest_release.tag`).
- Run:
  ```bash
  python agent/plan.py --probe .sidecar/probe.json --mode <solo|dual|multi> --model <model_id> --out .sidecar/plan.json
  ```
  *(Without a probe file, pass `--os`, `--vram-gb`, `--ram-gb`, and `--live-ai` if an AI is currently running.)*
- Show the user a short table:
  - Installed vs Latest weekly version for **Basalt**, **Project Maya**, and **Strata**
  - Recommended engine, model pack, disk space needed, and deployment strategy (`sidecar_staged_cutover` or `direct_deploy`).

### Step 3 — CONFIRM (Wait for User OK)
- **CRITICAL SIDECAR RULE**: If `plan.json` has `"do_not_kill_running_ai": true`, **NEVER kill, stop, or overwrite the currently running AI engine!**
- Tell the user: *"A live AI is currently running on this GPU. I will stage the new version into a sidecar folder (`staging_dir`) without interrupting our session, and generate a 1-command cutover script."*
- Ask the user to confirm before staging.

### Step 4 — STAGE (Side-by-Side Safe Preparation)
- After user confirmation, run:
  ```bash
  python agent/stage.py --plan .sidecar/plan.json --download
  ```
  *(Omit `--download` if only generating scripts/configs.)*
- Verify `ok: true` and `running_ai_untouched: true` in the JSON output.

### Step 5 — HANDOFF (Actionable User Feedback Only)
- Report ONLY:
  1. What engine & version was staged and where (`staged_dir`)
  2. Any model-specific `gotchas` from `plan.json`
  3. The exact 1-command cutover (`cutover_script`) the user should run after closing/pausing the current AI to stop the old engine and boot the new one (auto-rolls back if health check fails).

---

## Maintainer Weekly Release Command (Not for End-User Agents)
```bash
python scripts/sync_weekly_catalog.py --snapshot
```
