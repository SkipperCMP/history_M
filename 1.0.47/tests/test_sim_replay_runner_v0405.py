import json
import unittest
import tempfile
from pathlib import Path

from scripts.headless_smoke import smoke_status


class TestSimReplayRunnerV0405(unittest.TestCase):
    def test_replay_runner_validates_meta_assertions(self):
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
            metas = list(replays_dir.glob("*.meta.json"))
            self.assertEqual(len(metas), 1)

            meta = json.loads(metas[0].read_text(encoding="utf-8"))
            run_id = meta.get("run_id")
            self.assertTrue(isinstance(run_id, str) and run_id)

            # 0.4.11: sessions manifest assertions.
            self.assertTrue(isinstance(meta.get("sessions_artifact"), str) and meta.get("sessions_artifact"))
            self.assertTrue(isinstance(meta.get("sessions_total"), int))
            self.assertTrue(isinstance(meta.get("sessions_manifest_sha256"), str) and meta.get("sessions_manifest_sha256"))

            sessions_path = (runtime_root / "replays" / str(meta.get("sessions_artifact"))).resolve()
            self.assertTrue(sessions_path.exists())

            res2 = smoke_status(str(runtime_root), replay_run_id=run_id)
            self.assertEqual(res2, "OK")