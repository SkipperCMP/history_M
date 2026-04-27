import json
import unittest
import tempfile
from pathlib import Path

from scripts.headless_smoke import smoke_status


class TestSimReplayClockV0410(unittest.TestCase):
    def test_replay_clock_produces_stable_event_timestamps(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            r1 = smoke_status(
                str(runtime_root),
                sim_autoloop=3,
                sim_scenario="buy",
                sim_fidelity="high",
                sim_clock_mode="replay",
            )
            self.assertEqual(r1, "OK")

            r2 = smoke_status(
                str(runtime_root),
                sim_autoloop=3,
                sim_scenario="buy",
                sim_fidelity="high",
                sim_clock_mode="replay",
            )
            self.assertEqual(r2, "OK")

            replays = runtime_root / "replays"
            metas = sorted(replays.glob("*.meta.json"))
            self.assertEqual(len(metas), 2)

            meta_a = json.loads(metas[0].read_text(encoding="utf-8"))
            meta_b = json.loads(metas[1].read_text(encoding="utf-8"))
            self.assertEqual(meta_a.get("replay_hash"), meta_b.get("replay_hash"))

            run_a = meta_a.get("run_id")
            run_b = meta_b.get("run_id")
            self.assertTrue(isinstance(run_a, str) and run_a)
            self.assertTrue(isinstance(run_b, str) and run_b)

            ev_a = replays / f"{run_a}.events.jsonl"
            ev_b = replays / f"{run_b}.events.jsonl"
            self.assertTrue(ev_a.exists())
            self.assertTrue(ev_b.exists())

            def ts_list(p: Path) -> list[str]:
                out: list[str] = []
                for ln in p.read_text(encoding="utf-8").splitlines():
                    if not ln.strip():
                        continue
                    d = json.loads(ln)
                    out.append(str(d.get("ts_utc")))
                return out

            self.assertEqual(ts_list(ev_a), ts_list(ev_b))