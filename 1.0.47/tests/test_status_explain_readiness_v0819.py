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


class TestStatusExplainReadinessV0819(unittest.TestCase):
    def test_status_includes_explain_readiness_surface(self):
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
            self.assertIn("explain_readiness", st)

            er = st["explain_readiness"]
            self.assertEqual(er["version"], 1)
            self.assertEqual(er["status"], "ATTENTION")
            self.assertEqual(er["ready"], True)
            self.assertEqual(er["coverage_ratio"], "10/10")
            self.assertEqual(er["missing_surfaces"], [])
            self.assertEqual(er["primary_reason_code"], "REPLAY_COMPARE_MISMATCH")
            self.assertEqual(
                er["recommended_operator_action"],
                "Inspect compare diffs and incident artifacts before trusting replay parity.",
            )
            self.assertEqual(
                er["surfaces_checked"],
                [
                    "safe_mode_explain",
                    "cold_start_diagnostics",
                    "incident_replay_readiness",
                    "operator_status_overview",
                    "replay_analysis",
                    "incident_mode",
                    "incident_timeline",
                    "explain_consistency",
                    "operator_explain_summary",
                    "invariant_validation",
                ],
            )
            self.assertIn("status=ATTENTION", er["summary"])
            self.assertIn("ready=yes", er["summary"])
            self.assertIn("coverage=10/10", er["summary"])
            self.assertIn("missing=0", er["summary"])