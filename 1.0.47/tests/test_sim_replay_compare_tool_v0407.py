import json
import unittest
import tempfile
from pathlib import Path

from scripts.headless_smoke import smoke_status
from scripts.replay_compare import compare_runs


class TestSimReplayCompareToolV0407(unittest.TestCase):
    def test_compare_tool_matches_same_replay_hash_runs(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            r1 = smoke_status(
                str(runtime_root),
                sim_autoloop=3,
                sim_scenario="buy",
                sim_fidelity="high",
            )
            self.assertEqual(r1, "OK")

            r2 = smoke_status(
                str(runtime_root),
                sim_autoloop=3,
                sim_scenario="buy",
                sim_fidelity="high",
            )
            self.assertEqual(r2, "OK")

            replays = runtime_root / "replays"
            metas = sorted(replays.glob("*.meta.json"))
            self.assertEqual(len(metas), 2)

            meta_a = json.loads(metas[0].read_text(encoding="utf-8"))
            meta_b = json.loads(metas[1].read_text(encoding="utf-8"))

            run_a = meta_a.get("run_id")
            run_b = meta_b.get("run_id")
            self.assertTrue(isinstance(run_a, str) and run_a)
            self.assertTrue(isinstance(run_b, str) and run_b)

            res = compare_runs(str(runtime_root), run_a=run_a, run_b=run_b, strict_trace=False, write_report=True)
            self.assertTrue(res.ok, json.dumps(res.report, ensure_ascii=False, indent=2))

            # Report artifact should exist.
            rep_name = res.report.get("report_artifact")
            self.assertTrue(isinstance(rep_name, str) and rep_name)
            rep_path = replays / rep_name
            self.assertTrue(rep_path.exists())