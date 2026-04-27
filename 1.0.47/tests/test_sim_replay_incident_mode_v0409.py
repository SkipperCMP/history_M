import json
import unittest
import tempfile
from pathlib import Path

from scripts.headless_smoke import smoke_status
from scripts.replay_compare import compare_runs


class TestSimReplayIncidentModeV0409(unittest.TestCase):
    def test_incident_written_on_compare_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            # Create two valid runs with different scenarios => mismatch by replay_hash.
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
                sim_scenario="close",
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
            self.assertFalse(res.ok)
            self.assertEqual(res.report.get("status"), "MISMATCH")

            incidents_dir = replays / "incidents"
            self.assertTrue(incidents_dir.exists())
            incident_files = sorted(incidents_dir.glob("incident_replay_compare__*.json"))
            self.assertTrue(len(incident_files) >= 1)

            rep = json.loads(incident_files[-1].read_text(encoding="utf-8"))
            self.assertEqual(rep.get("incident_kind"), "replay_compare")
            self.assertIn(rep.get("status"), {"MISMATCH", "RUN_INVALID", "MISSING_ARTIFACT"})
            self.assertIsInstance(rep.get("run_ids"), list)
            self.assertIsInstance(rep.get("artifacts"), dict)
            self.assertIsInstance(rep.get("details"), dict)