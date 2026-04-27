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


class TestStatusIncidentTimelineV0816(unittest.TestCase):
    def test_status_includes_incident_timeline_surface(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-10T00:00:00+00:00",
                    status={
                        "snapshot_artifact_status": "OK",
                        "state_artifact_status": "OK",
                    },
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
                        "compared_at_utc": "2026-03-10T00:00:10Z",
                        "strict_trace": False,
                        "diffs": ["decision_trace", "positions"],
                    },
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )

            (incidents / "incident_replay_compare__run_a__run_b__20260310T000011Z.json").write_text(
                json.dumps(
                    {
                        "incident_kind": "replay_compare",
                        "status": "MISMATCH",
                        "created_at_utc": "2026-03-10T00:00:11Z",
                        "run_ids": ["run_a", "run_b"],
                    },
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )

            services = CoreServices(clock=_DummyClock("2026-03-10T00:01:00+00:00"), storage=storage)
            svc = StatusService(services)
            res = svc.get_latest_snapshot()

            self.assertEqual(res.reason_code, "OK")
            self.assertIsNotNone(res.snapshot)

            st = res.snapshot.status
            self.assertIn("incident_timeline", st)

            it = st["incident_timeline"]
            self.assertEqual(it["version"], 1)
            self.assertEqual(it["status"], "ATTENTION")
            self.assertEqual(it["primary_reason_code"], "REPLAY_COMPARE_MISMATCH")
            self.assertEqual(
                it["recommended_operator_action"],
                "Inspect compare diffs and incident artifacts before trusting replay parity.",
            )
            self.assertEqual(it["item_count"], 3)
            self.assertIn("status=ATTENTION", it["summary"])
            self.assertIn("items=3", it["summary"])
            self.assertIn("incident_active=yes", it["summary"])

            items = it["items"]
            self.assertEqual(items[0]["kind"], "incident")
            self.assertEqual(items[0]["status"], "MISMATCH")
            self.assertEqual(items[1]["kind"], "compare_report")
            self.assertEqual(items[1]["details"], "decision_trace, positions")
            self.assertEqual(items[2]["kind"], "incident_mode")