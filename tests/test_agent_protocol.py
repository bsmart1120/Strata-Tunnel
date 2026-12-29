import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestAgentProtocol(unittest.TestCase):
    def test_catalog_exists_and_has_three_engines(self):
        cat_path = ROOT / "catalog" / "releases" / "latest.json"
        self.assertTrue(cat_path.exists(), "catalog/releases/latest.json must exist")
        data = json.loads(cat_path.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 2)
        for eng in ("basalt", "maya", "strata"):
            self.assertIn(eng, data["engines"])
            rel = data["engines"][eng]["latest_release"]
            self.assertTrue(rel.get("tag", "").startswith("v"), f"{eng} tag invalid: {rel}")

    def test_agents_md_is_compact_for_35b_models(self):
        txt = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        # Keep under 4500 chars (~1200 tokens) so 35B-A3B never gets overwhelmed
        self.assertLess(len(txt), 4500)
        for kw in ("agent/probe.py", "agent/plan.py", "agent/stage.py", "do_not_kill_running_ai"):
            self.assertIn(kw, txt)

    def test_plan_and_sidecar_stage_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            probe_file = td_path / "probe.json"
            plan_file = td_path / "plan.json"
            stage_out = td_path / "staged_sidecar"

            # Simulate a live 5070 node currently running an older Basalt v0.11.0
            fake_probe = {
                "schema_version": 2,
                "node_count": 1,
                "cluster_total_vram_gb": 12.0,
                "cluster_max_ram_gb": 64.0,
                "any_live_ai_running": True,
                "recommended_cutover_policy": "sidecar_staged_cutover",
                "nodes": [
                    {
                        "host": "gpu-node-1",
                        "reachable": True,
                        "os": "linux",
                        "arch": "x64",
                        "platform_key": "linux-x64",
                        "gpus": [{"name": "RTX 5070", "vram_used_mib": 10800, "vram_total_mib": 12227, "compute_cap": "12.0"}],
                        "total_vram_gb": 12.0,
                        "ram_total_gb": 64.0,
                        "ram_avail_gb": 16.0,
                        "disk_free_gb": 200.0,
                        "installed_engines": {"basalt": "v0.11.0"},
                        "live_ai_running": True,
                    }
                ],
            }
            probe_file.write_text(json.dumps(fake_probe), encoding="utf-8")

            p1 = subprocess.run(
                [
                    sys.executable, str(ROOT / "agent" / "plan.py"),
                    "--probe", str(probe_file),
                    "--mode", "solo",
                    "--model", "hy4.1-flash",
                    "--out", str(plan_file),
                ],
                capture_output=True, text=True, check=True,
            )
            plan = json.loads(p1.stdout)
            self.assertTrue(plan["ok"])
            self.assertEqual(plan["selected_engine"], "basalt")
            self.assertEqual(plan["deployment_strategy"], "sidecar_staged_cutover")
            self.assertTrue(plan["do_not_kill_running_ai"])
            self.assertTrue(plan["version_matrix"]["basalt"]["upgrade_available"])

            p2 = subprocess.run(
                [
                    sys.executable, str(ROOT / "agent" / "stage.py"),
                    "--plan", str(plan_file),
                    "--stage-root", str(stage_out),
                ],
                capture_output=True, text=True, check=True,
            )
            staged = json.loads(p2.stdout)
            self.assertTrue(staged["ok"])
            self.assertTrue(staged["running_ai_untouched"])
            self.assertTrue((stage_out / "cutover.sh").exists())
            self.assertTrue((stage_out / "start.sh").exists())
            self.assertNotIn("\r\n", (stage_out / "cutover.sh").read_bytes().decode("utf-8"))

    def test_no_private_ips_or_personal_paths_leaked(self):
        forbidden = ["192.168.0.", "10.77.0.", "C:\\Work\\", "VicBox", "vic5070"]
        for p in ROOT.rglob("*"):
            if ".git" in p.parts or p.is_dir() or p.suffix in (".png", ".jpg", ".pyc"):
                continue
            if p.name == "test_agent_protocol.py":
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for bad in forbidden:
                self.assertNotIn(bad, txt, f"Leaked '{bad}' in {p}")


if __name__ == "__main__":
    unittest.main()
