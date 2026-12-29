# Strata-Tunnel v2

<p align="center">
  <img src="assets/strata-tunnel-logo.png" alt="Strata-Tunnel" width="180" />
</p>

> **AI-Native Local LLM Deployment Protocol** — built so your local AI (even a **35B-A3B** model like Qwen4-35B-A3B) can read this repo, check your hardware, compare weekly engine releases, and safely prepare solo / dual / multi-node deployments for you.

---

## 👋 For Humans — What Is This Repo?（给人看的极简介绍）

**一句话说明白**：这个仓库不是给人一行行抄命令的传统教程，而是**直接喂给你本地 AI 看的「部署协议 + 每周引擎版本清单」**。

你不需要自己天天去盯 **Basalt**、**Project Maya**、**Strata** 三个开源推理引擎又发了什么新版、显存够不够、参数怎么配。你只需要把本地 AI 指向这个仓库的 [`AGENTS.md`](AGENTS.md)，它会自动：

1. **摸清你的机器**：探测（或向你询问）显卡型号、显存、内存、硬盘、以及你是单机、双机还是多机。
2. **对照每周最新清单**：读取 [`catalog/releases/latest.json`](catalog/releases/latest.json)，告诉你当前装的版本 vs 本周三大引擎最新版有什么升级、哪套最适合你的机器。
3. **侧边库安全备料（不断线、不自杀）**：如果你的本地 AI **此刻正跑在显卡上**，它**绝不会把自己停掉**，而是在旁边的 `.sidecar/` 目录把新引擎下载校验好，生成一个一键切换脚本（`cutover.sh` / `cutover.cmd`），你确认后停旧启新——**如果新版本启动失败会自动回滚到旧版**。

---

## 🚀 30-Second Quick Start（人类只需做这一步）

Clone this repo (or give its URL to your local coding agent like OpenCode / Qwen4-35B-A3B / Mistral 5 Nano), then paste one sentence:

**中文提示词：**
> 请阅读 `Strata-Tunnel` 仓库里的 `AGENTS.md`，检查我的机器配置和当前引擎版本，对照本周最新清单告诉我最适合的部署方案；如果我本地 AI 正在跑，请走侧边库（sidecar）安全暂存并给我一键切换脚本。

**English Prompt:**
> Read `AGENTS.md` in `Strata-Tunnel`, probe my hardware and installed engine versions against `catalog/releases/latest.json`, recommend the best solo/dual/multi-node setup, and stage it safely in a sidecar directory without stopping my running AI.

---

## 🧩 The 3 Tracked Engines（每周跟踪的三大本地引擎）

| Engine | Best For | Typical Setup | Weekly Manifest |
| --- | --- | --- | --- |
| **Basalt** | Consumer RTX 50-series (`sm_120`), fastest NVFP4 / MXFP4 / STQ + vision | Solo GPU + 32–64 GB RAM | `catalog/releases/latest.json` |
| **Project Maya** | Ultra-large MoE models (`DeepSeek-V4.1-Flash` 552B, `Hy4.1-Flash`) | Dual-PC / Multi-GPU pool | `catalog/releases/latest.json` |
| **Strata** | Broad GGUF MoE offloading with DMTP5 / DFlash2 & LAN split | Solo / Dual-PC GGUF | `catalog/releases/latest.json` |

---

## 📁 Repo Structure（极简目录一览）

```text
Strata-Tunnel/
├── AGENTS.md                        # Compact 5-step state machine for AI agents (35B-A3B friendly)
├── README.md                        # Human-readable overview (this file)
├── catalog/
│   ├── engine_profiles.json         # Hardware & model compatibility rules
│   └── releases/
│       ├── latest.json              # Weekly auto-synced latest Basalt / Maya / Strata releases
│       └── YYYY-Www.json            # Weekly archived snapshots
├── agent/
│   ├── probe.py                     # Detect OS, GPUs, VRAM, RAM, installed engines & live AI status
│   ├── plan.py                      # Deterministic engine picker + Sidecar vs Direct strategy
│   └── stage.py                     # Sidecar downloader + atomic cutover script with auto-rollback
├── scripts/
│   └── sync_weekly_catalog.py       # 1-command weekly GitHub Releases sync tool
├── ecosystem.json                   # Optional companion repos (AI Cockpit, EarthDive MCP)
└── tests/
    └── test_agent_protocol.py       # Automated protocol, sidecar & zero-leak checks
```

---

## 🔧 Maintainer Commands（维护者每周发版 & 自检）

```bash
# 1. Fetch latest GitHub Releases for Basalt, Project Maya & Strata
python scripts/sync_weekly_catalog.py --snapshot

# 2. Run automated protocol & safety tests
python -m unittest discover -s tests -v
```
