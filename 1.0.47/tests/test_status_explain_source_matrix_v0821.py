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


class TestStatusExplainSourceMatrixV0821(unittest.TestCase):
    def test_status_includes_explain_source_matrix_complete(self):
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

            esm = res.snapshot.status["explain_source_matrix"]
            self.assertEqual(esm["version"], 1)
            self.assertEqual(esm["status"], "COMPLETE")
            self.assertEqual(esm["coverage_ratio"], "11/11")
            self.assertEqual(esm["missing_sources"], [])
            self.assertEqual(esm["primary_reason_code"], "OK")
            self.assertEqual(
                esm["recommended_operator_action"],
                "Explain source surfaces are complete for operator review.",
            )
            self.assertEqual(
                esm["source_statuses"]["incident_replay_readiness"],
                "READY",
            )
            self.assertEqual(
                esm["source_statuses"]["explain_readiness"],
                "READY",
            )
            self.assertEqual(
                esm["source_statuses"]["explain_completeness"],
                "COMPLETE",
            )
            self.assertIn("readiness=READY", esm["summary"])
            self.assertIn("completeness=COMPLETE", esm["summary"])

    def test_status_marks_explain_source_matrix_attention_when_completeness_is_degraded(self):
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

            esm = res.snapshot.status["explain_source_matrix"]
            self.assertEqual(esm["status"], "ATTENTION")
            self.assertEqual(esm["coverage_ratio"], "11/11")
            self.assertEqual(esm["missing_sources"], [])
            self.assertEqual(esm["primary_reason_code"], "EXPLAIN_DIMENSIONS_MISSING")
            self.assertEqual(
                esm["recommended_operator_action"],
                "Review missing explain dimensions before trusting operator-facing explain completeness.",
            )
            self.assertEqual(
                esm["source_statuses"]["explain_readiness"],
                "READY",
            )
            self.assertEqual(
                esm["source_statuses"]["explain_completeness"],
                "ATTENTION",
            )
            self.assertIn("completeness=ATTENTION", esm["summary"])