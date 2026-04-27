import json
import unittest
import tempfile
from pathlib import Path

from scripts.headless_smoke import smoke_status


class TestSimReplayMvpArtifactV0404(unittest.TestCase):
    def test_sim_autoloop_writes_per_run_event_stream_artifact(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(
                str(runtime_root),
                sim_autoloop=3,
                sim_scenario="buy",
                sim_fidelity="high",
            )
            self.assertEqual(reason, "OK")

            replays_dir = runtime_root / "replays"
            self.assertTrue(replays_dir.exists())

            metas = list(replays_dir.glob("*.meta.json"))
            self.assertEqual(len(metas), 1, f"Expected 1 meta artifact, got: {metas}")

            meta = json.loads(metas[0].read_text(encoding="utf-8"))
            run_id = meta.get("run_id")
            replay_hash = meta.get("replay_hash")
            self.assertTrue(isinstance(run_id, str) and run_id)
            self.assertTrue(isinstance(replay_hash, str) and replay_hash)
            self.assertEqual(int(meta.get("artifact_version")), 1)
            self.assertEqual(meta.get("artifact_kind"), "sim_run_event_stream")
            self.assertEqual(int(meta.get("replay_spec_version")), 1)

            ev_path = replays_dir / f"{run_id}.events.jsonl"
            self.assertTrue(ev_path.exists(), f"Missing events artifact: {ev_path}")

            lines = ev_path.read_text(encoding="utf-8").strip().splitlines()
            self.assertTrue(len(lines) > 0)

            # All events in per-run artifact must be tagged with run_id + replay_hash.
            for ln in lines:
                d = json.loads(ln)
                payload = d.get("payload")
                self.assertIsInstance(payload, dict)
                self.assertEqual(payload.get("run_id"), run_id)
                self.assertEqual(payload.get("replay_hash"), replay_hash)
                self.assertEqual(int(payload.get("replay_spec_version")), 1)

            # Decision trace artifact (v0.4.6+): optional explainability stream.
            dt_path = replays_dir / f"{run_id}.decision_trace.jsonl"
            self.assertTrue(dt_path.exists(), f"Missing decision trace artifact: {dt_path}")

            self.assertTrue(isinstance(meta.get("decision_trace_artifact"), str) and meta.get("decision_trace_artifact"))
            self.assertTrue(isinstance(meta.get("decision_trace_sha256"), str) and meta.get("decision_trace_sha256"))
            self.assertTrue(int(meta.get("decision_trace_total")) >= 1)

            dt_lines = [ln for ln in dt_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(dt_lines), int(meta.get("decision_trace_total")))

            trace_refs = set()
            for ln in dt_lines:
                td = json.loads(ln)
                self.assertIsInstance(td.get("trace_id"), str)
                self.assertIsInstance(td.get("decision_trace_ref"), str)
                trace_refs.add(td.get("decision_trace_ref"))

            # Any event that has decision_trace_ref must have a corresponding entry in decision trace artifact.
            for ln in lines:
                d = json.loads(ln)
                payload = d.get("payload") or {}
                if isinstance(payload, dict) and payload.get("decision_trace_ref"):
                    self.assertIn(payload.get("decision_trace_ref"), trace_refs)