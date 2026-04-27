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


class TestStatusExplainReasonRegistryCoverageV0822(unittest.TestCase):
    def test_status_includes_reason_registry_coverage_complete(self):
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
                            "codes": {
                                "POLICY_ALLOW_READ_SNAPSHOT": "snapshot read is allowed",
                                "OK": "no active blocking reason",
                                "SIM_STRATEGY_SIGNAL_PRESENT": "strategy emitted actionable signal",
                            },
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
            ergc = res.snapshot.status["explain_reason_registry_coverage"]
            self.assertEqual(ergc["version"], 1)
            self.assertEqual(ergc["status"], "COMPLETE")
            self.assertEqual(ergc["coverage_ratio"], "3/3")
            self.assertEqual(ergc["missing_reason_codes"], [])
            self.assertEqual(ergc["primary_reason_code"], "OK")
            self.assertEqual(
                ergc["recommended_operator_action"],
                "Explain-facing reason codes are covered by the available reason registry surfaces.",
            )
            self.assertEqual(
                ergc["covered_reason_codes"],
                ["POLICY_ALLOW_READ_SNAPSHOT", "OK", "SIM_STRATEGY_SIGNAL_PRESENT"],
            )

    def test_status_marks_reason_registry_gaps(self):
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
                            "codes": {
                                "POLICY_ALLOW_READ_SNAPSHOT": "snapshot read is allowed",
                            },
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

            ergc = res.snapshot.status["explain_reason_registry_coverage"]
            self.assertEqual(ergc["status"], "ATTENTION")
            self.assertEqual(ergc["coverage_ratio"], "1/3")
            self.assertEqual(
                ergc["missing_reason_codes"],
                ["OK", "SIM_STRATEGY_SIGNAL_PRESENT"],
            )
            self.assertEqual(ergc["primary_reason_code"], "EXPLAIN_REASON_REGISTRY_GAPS")
            self.assertEqual(
                ergc["recommended_operator_action"],
                "Register missing explain-facing reason codes before trusting full operator diagnostics.",
            )