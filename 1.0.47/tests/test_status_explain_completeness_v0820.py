import json
import tempfile
import unittest
from pathlib import Path

from contracts.runtime import RuntimePaths
from contracts.snapshots import CoreSnapshot
from core.services import CoreServices
from core.status_service import StatusService
from infra.storage.file_runtime_io import FileRuntimeIO


class _DummyStorage:
    def __init__(self, snapshot: CoreSnapshot) -> None:
        self._snapshot = snapshot

    def read_snapshot(self):
        return self._snapshot

    def probe_state(self):
        return "MISSING"

    def read_state(self):
        return None

    def iter_events(self, limit: int = 200):
        return []


class _DummyClock:
    def __init__(self, now_utc_iso: str) -> None:
        self._now = str(now_utc_iso)

    def now_utc_iso(self) -> str:
        return self._now


class TestStatusExplainCompletenessV0820(unittest.TestCase):
    def test_status_includes_explain_completeness_surface(self):
        snap = CoreSnapshot(
            ts_utc="2026-03-10T00:00:00+00:00",
            status={
                "snapshot_artifact_status": "OK",
                "state_artifact_status": "OK",
                "policy_last_decision": {"decision": "ALLOW", "reason_code": "POLICY_ALLOW_READ_SNAPSHOT"},
                "policy_reason_registry": {
                    "version": 1,
                    "codes": {"POLICY_ALLOW_READ_SNAPSHOT": "snapshot read is allowed"},
                },
                "sim_strategy_tail": [
                    {
                        "ts_utc": "2026-03-10T00:00:01+00:00",
                        "reason_code": "SIM_STRATEGY_SIGNAL_PRESENT",
                        "payload": {
                            "strategy_id": "rocket_2_anchors_sim",
                            "action": "BUY",
                            "proposal_payload": {"qty": 1.0},
                        },
                    }
                ],
                "risk_precheck": {"version": 1, "ok": False, "violations": [{"reason_code": "RISK_DATA_STALE"}]},
                "risk_precheck_validation": {"version": 1, "ok": True, "issues": []},
                "risk_precheck_severity": "HARD",
            },
        )

        services = CoreServices(clock=_DummyClock("2026-03-10T00:01:00+00:00"), storage=_DummyStorage(snap))
        res = StatusService(services).get_latest_snapshot()

        self.assertEqual(res.reason_code, "OK")
        self.assertIsNotNone(res.snapshot)

        st = res.snapshot.status
        self.assertIn("explain_completeness", st)

        ec = st["explain_completeness"]
        self.assertEqual(ec["version"], 1)
        self.assertEqual(ec["status"], "ATTENTION")
        self.assertEqual(ec["coverage_ratio"], "5/5")
        self.assertEqual(ec["missing_dimensions"], [])
        self.assertEqual(ec["primary_reason_code"], "RISK_DATA_STALE")
        self.assertEqual(
            ec["recommended_operator_action"],
            "Verify market/risk inputs before re-arming REAL.",
        )
        self.assertEqual(
            ec["dimensions_checked"],
            [
                "signal_reason",
                "strategy_selection_reason",
                "risk_denial_reason",
                "position_sizing_reason",
                "policy_gate_reason",
            ],
        )
        self.assertIn("coverage=5/5", ec["summary"])

    def test_status_marks_missing_explain_dimensions(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-10T00:00:00+00:00",
                    status={
                        "snapshot_artifact_status": "OK",
                        "state_artifact_status": "OK",
                        "policy_last_decision": {
                            "decision": "ALLOW",
                            "reason_code": "POLICY_ALLOW_READ_SNAPSHOT",
                        },
                        "policy_reason_registry": {
                            "version": 1,
                            "codes": {"POLICY_ALLOW_READ_SNAPSHOT": "snapshot read is allowed"},
                        },
                        "risk_precheck": {"version": 1, "ok": True, "violations": []},
                        "risk_precheck_validation": {"version": 1, "ok": True, "issues": []},
                        "risk_precheck_severity": "OK",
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
                        "status": "MATCH",
                        "compared_at_utc": "2026-03-10T00:00:10Z",
                        "strict_trace": False,
                        "diffs": [],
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
                        "status": "RESOLVED",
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
            res = StatusService(services).get_latest_snapshot()

            self.assertEqual(res.reason_code, "OK")
            self.assertIsNotNone(res.snapshot)

            st = res.snapshot.status
            self.assertIn("incident_replay_readiness", st)
            self.assertEqual(st["incident_replay_readiness"]["status"], "READY")
            self.assertIn("explain_readiness", st)
            self.assertEqual(st["explain_readiness"]["status"], "READY")

            ec = st["explain_completeness"]
            self.assertEqual(ec["status"], "ATTENTION")
            self.assertEqual(ec["coverage_ratio"], "2/5")
            self.assertEqual(
                ec["missing_dimensions"],
                ["signal_reason", "strategy_selection_reason", "position_sizing_reason"],
            )
            self.assertEqual(ec["primary_reason_code"], "EXPLAIN_DIMENSIONS_MISSING")
            self.assertEqual(
                ec["recommended_operator_action"],
                "Review missing explain dimensions before trusting operator-facing explain completeness.",
            )