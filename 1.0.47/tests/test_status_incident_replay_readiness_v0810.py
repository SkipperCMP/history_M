import json
import tempfile
import unittest
from pathlib import Path

from contracts.runtime import RuntimePaths
from contracts.snapshots import CoreSnapshot
from core.services import CoreServices
from core.status_service import StatusService
from infra.storage.file_runtime_io import FileRuntimeIO


class _DummyClock:
    def __init__(self, now_utc_iso: str) -> None:
        self._now = str(now_utc_iso)

    def now_utc_iso(self) -> str:
        return self._now


class TestStatusIncidentReplayReadinessV0810(unittest.TestCase):
    def test_status_includes_incident_replay_readiness_surface(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-08T00:00:00+00:00",
                    status={"hello": "world"},
                )
            )

            replays = Path(td) / "replays"
            incidents = replays / "incidents"
            incidents.mkdir(parents=True, exist_ok=True)

            (replays / "run_a.meta.json").write_text("{}", encoding="utf-8")
            (replays / "run_a.events.jsonl").write_text("", encoding="utf-8")
            (replays / "run_a.decision_trace.jsonl").write_text("", encoding="utf-8")

            (replays / "compare_run_a__run_b.json").write_text(
                json.dumps(
                    {
                        "status": "MISMATCH",
                        "compared_at_utc": "2026-03-08T00:00:10Z",
                        "strict_trace": False,
                        "diffs": ["decision_trace"],
                    },
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )

            (incidents / "incident_replay_compare__run_a__run_b__20260308T000011Z.json").write_text(
                json.dumps(
                    {
                        "incident_kind": "replay_compare",
                        "status": "MISMATCH",
                        "created_at_utc": "2026-03-08T00:00:11Z",
                        "run_ids": ["run_a", "run_b"],
                    },
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )

            services = CoreServices(clock=_DummyClock("2026-03-08T00:01:00+00:00"), storage=storage)
            svc = StatusService(services)
            res = svc.get_latest_snapshot()

            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertIn("incident_replay_readiness", st)
            irr = st["incident_replay_readiness"]

            self.assertEqual(irr["version"], 1)
            self.assertEqual(irr["status"], "READY")
            self.assertTrue(irr["replays_dir_exists"])
            self.assertTrue(irr["incidents_dir_exists"])

            self.assertEqual(irr["replay_meta_count"], 1)
            self.assertEqual(irr["replay_events_count"], 1)
            self.assertEqual(irr["decision_trace_count"], 1)
            self.assertEqual(irr["compare_report_count"], 1)
            self.assertEqual(irr["incident_count"], 1)

            self.assertIn("meta=1", irr["summary"])
            self.assertIn("compare=1", irr["summary"])
            self.assertIn("incidents=1", irr["summary"])

            self.assertEqual(irr["latest_compare_report"]["name"], "compare_run_a__run_b.json")
            self.assertEqual(irr["latest_compare_report"]["status"], "MISMATCH")
            self.assertEqual(irr["latest_compare_report"]["diffs"], ["decision_trace"])

            self.assertEqual(
                irr["latest_incident"]["name"],
                "incident_replay_compare__run_a__run_b__20260308T000011Z.json",
            )
            self.assertEqual(irr["latest_incident"]["incident_kind"], "replay_compare")
            self.assertEqual(irr["latest_incident"]["status"], "MISMATCH")