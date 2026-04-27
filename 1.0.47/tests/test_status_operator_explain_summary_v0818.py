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


class TestStatusOperatorExplainSummaryV0818(unittest.TestCase):
    def test_status_includes_operator_explain_summary_surface(self):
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
            self.assertIn("operator_explain_summary", st)

            oes = st["operator_explain_summary"]
            self.assertEqual(oes["version"], 1)
            self.assertEqual(oes["status"], "ATTENTION")
            self.assertEqual(oes["operator_priority"], "HIGH")
            self.assertEqual(oes["requires_attention"], True)
            self.assertEqual(oes["headline"], "Operator attention required: REPLAY_COMPARE_MISMATCH.")
            self.assertEqual(oes["primary_reason_code"], "REPLAY_COMPARE_MISMATCH")
            self.assertEqual(
                oes["recommended_operator_action"],
                "Inspect compare diffs and incident artifacts before trusting replay parity.",
            )
            self.assertEqual(
                oes["sources"],
                [
                    "operator_status_overview",
                    "replay_analysis",
                    "incident_mode",
                    "incident_timeline",
                    "explain_consistency",
                    "real_operator_gate",
                    "real_risk_execution_gate",
                    "real_operator_workflow",
                    "real_behavior_change_control",
                    "real_intent_chain",
                    "real_execution_attempt",
                ],
            )
            self.assertEqual(oes["workflow_status"], "IDLE")
            self.assertEqual(oes["workflow_stage"], "NONE")
            self.assertEqual(oes["workflow_intent_id"], "-")
            self.assertEqual(oes["workflow_execution_status"], "NONE")
            self.assertEqual(oes["workflow_last_step_type"], "-")
            self.assertEqual(oes["workflow_blockers"], [])
            self.assertEqual(oes["workflow_actions_preview"], [])
            self.assertEqual(oes["workflow_checkpoint"], "IDLE")
            self.assertEqual(oes["workflow_ready_for_execution"], False)
            self.assertEqual(oes["workflow_next_action"], "No active REAL intent is present.")
            self.assertEqual(oes["behavior_checkpoint"], "REPLAY_DRIFT")
            self.assertEqual(oes["behavior_requires_attention"], True)
            self.assertIn("checkpoint=REPLAY_DRIFT", oes["behavior_summary"])

            bcc = st["real_behavior_change_control"]
            self.assertEqual(bcc["version"], 1)
            self.assertEqual(bcc["status"], "ATTENTION")
            self.assertEqual(bcc["checkpoint"], "REPLAY_DRIFT")
            self.assertEqual(bcc["requires_attention"], True)
            self.assertEqual(bcc["primary_reason_code"], "REPLAY_COMPARE_MISMATCH")

            pc = st["performance_contracts"]
            self.assertEqual(pc["version"], 1)
            self.assertEqual(pc["status"], "DEGRADED")
            self.assertEqual(pc["contract_mode"], "RUNTIME_ENFORCEMENT")
            self.assertEqual(pc["checkpoint"], "SNAPSHOT_STALE")
            self.assertEqual(pc["requires_attention"], True)
            self.assertEqual(pc["cold_start_budget_sec"], 3)
            self.assertEqual(pc["ram_budget_mb"], 200)
            self.assertEqual(pc["ui_fps_budget"], 30)
            self.assertEqual(pc["enforcement_status"], "UNOBSERVABLE")
            self.assertEqual(pc["cold_start_contract_ok"], False)
            self.assertEqual(pc["memory_contract_ok"], False)
            self.assertEqual(pc["ui_fps_contract_ok"], False)
            self.assertIn("enforcement_status=UNOBSERVABLE", pc["enforcement_summary"])
            self.assertEqual(pc["primary_reason_code"], "SNAPSHOT_STALE")
            self.assertEqual(
                pc["sources_checked"],
                [
                    "snapshot_freshness",
                    "explain_freshness",
                    "monitoring_state",
                    "market_chart_surface",
                ],
            )
            self.assertIn("contract_mode=RUNTIME_ENFORCEMENT", pc["summary"])

            pr = st["position_recovery"]
            self.assertEqual(pr["version"], 1)
            self.assertEqual(pr["status"], "EMPTY")
            self.assertEqual(pr["recovery_source"], "NONE")
            self.assertEqual(pr["positions_detected"], 0)
            self.assertEqual(pr["positions_recovered"], 0)
            self.assertEqual(pr["recovery_confidence"], "HIGH")
            self.assertEqual(pr["inconsistencies"], [])
            self.assertEqual(pr["warnings"], [])
            self.assertEqual(pr["primary_reason_code"], "NO_OPEN_POSITIONS")
            self.assertEqual(pr["recommended_operator_action"], "No recovery action required.")
            self.assertEqual(
                pr["sources_checked"],
                [
                    "cold_start_diagnostics",
                    "sim_positions_surface",
                    "replay_analysis",
                    "snapshot_artifact_status",
                    "state_artifact_status",
                ],
            )
            self.assertIn("status=EMPTY", pr["summary"])

            rw = st["recovery_wizard"]
            self.assertEqual(rw["version"], 1)
            self.assertEqual(rw["status"], "READY")
            self.assertEqual(rw["wizard_step"], "COMPLETE")
            self.assertEqual(rw["headline"], "No recovery actions required")
            self.assertEqual(rw["primary_reason_code"], "RECOVERY_OK")
            self.assertEqual(rw["recommended_operator_action"], "System state is consistent after restart.")
            self.assertEqual(rw["next_steps"], [])
            self.assertEqual(rw["navigation_hints"], [])
            self.assertEqual(rw["sources_checked"], ["position_recovery"])
            self.assertIn("wizard=COMPLETE", rw["summary"])

            self.assertIn("status=ATTENTION", oes["summary"])
            self.assertIn("priority=HIGH", oes["summary"])
            self.assertIn("replay_status=MISMATCH", oes["summary"])
            self.assertIn("incident_active=yes", oes["summary"])
            self.assertIn("timeline_items=3", oes["summary"])
            self.assertIn("workflow=IDLE/NONE", oes["summary"])


    def test_status_includes_operator_attention_surface(self):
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
            self.assertIn("operator_attention_surface", st)

            surf = st["operator_attention_surface"]
            self.assertEqual(surf["version"], 1)
            self.assertEqual(surf["status"], "ATTENTION")
            self.assertEqual(surf["focus_zone"], "SYSTEM")
            self.assertEqual(surf["priority"], "HIGH")
            self.assertEqual(surf["primary_reason_code"], "REPLAY_COMPARE_MISMATCH")
            self.assertIn("System diagnostics", surf["headline"])
            self.assertIn("Inspect compare diffs", surf["recommended_operator_action"])
            self.assertIn("OPERATOR_STATUS_OVERVIEW", surf["attention_targets"])
            self.assertIn("MONITORING_STATE", surf["attention_targets"])
            self.assertIn("OPERATOR_EXPLAIN_SUMMARY", surf["attention_targets"])

            self.assertIn("navigation_hints", surf)
            self.assertIsInstance(surf["navigation_hints"], list)
            self.assertGreaterEqual(len(surf["navigation_hints"]), 3)
            self.assertEqual(
                surf["navigation_hints"][0],
                {
                    "target": "OPERATOR_STATUS_OVERVIEW",
                    "panel_key": "operator_status_overview",
                    "tab_key": "market",
                    "tab_name": "Market",
                    "panel_title": "Operator Status Overview",
                },
            )
            self.assertEqual(
                surf["primary_navigation_hint"],
                {
                    "target": "OPERATOR_STATUS_OVERVIEW",
                    "panel_key": "operator_status_overview",
                    "tab_key": "market",
                    "tab_name": "Market",
                    "panel_title": "Operator Status Overview",
                },
            )

            self.assertIn("status=ATTENTION", surf["summary"])
            self.assertIn("focus_zone=SYSTEM", surf["summary"])


    def test_status_operator_attention_can_focus_real_operator_workflow(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-14T00:00:00+00:00",
                    status={
                        "snapshot_artifact_status": "OK",
                        "state_artifact_status": "OK",
                        "real_intent_chain": {
                            "version": 1,
                            "status": "OK",
                            "intent_id": "intent_real_001",
                            "steps": [
                                {
                                    "ts_utc": "2026-03-14T00:00:00+00:00",
                                    "type": "REAL_INTENT_CREATED",
                                    "reason_code": "OK",
                                    "note": None,
                                },
                                {
                                    "ts_utc": "2026-03-14T00:00:01+00:00",
                                    "type": "REAL_INTENT_EVALUATED",
                                    "reason_code": "OK",
                                    "note": "stage=READY allowed=True",
                                },
                            ],
                        },
                        "real_operator_workflow": {
                            "version": 1,
                            "schema_version": 1,
                            "status": "WAIT_CONFIRM",
                            "summary": "status=WAIT_CONFIRM intent_id=intent_real_001 confirm=NEED_CONFIRM operator_gate_ready=no risk_gate_ready=no execution_status=NONE blockers=CONFIRM_MISSING",
                            "intent_id": "intent_real_001",
                            "confirm_status": "NEED_CONFIRM",
                            "operator_gate_ready": False,
                            "risk_gate_ready": False,
                            "execution_status": "NONE",
                            "last_step_type": "REAL_INTENT_EVALUATED",
                            "blockers": ["CONFIRM_MISSING"],
                            "next_action": "Create the manual confirm artifact for the active REAL intent before execution can proceed.",
                            "sources": ["real_operator_gate", "real_risk_execution_gate", "real_intent_chain", "real_execution_attempt"],
                        },
                        "real_behavior_change_control": {
                            "version": 1,
                            "status": "STABLE",
                            "checkpoint": "STABLE",
                            "requires_attention": False,
                            "summary": "status=STABLE checkpoint=STABLE replay_status=UNAVAILABLE explain_consistency=CONSISTENT workflow_checkpoint=WAIT_CONFIRM execution_status=NONE",
                            "primary_reason_code": "OK",
                            "recommended_operator_action": "Behavioral diagnostics are stable under the current replay/explain surfaces.",
                            "sources_checked": ["replay_analysis", "explain_consistency", "real_operator_workflow", "real_execution_attempt"],
                        },
                        "real_operator_gate": {
                            "version": 1,
                            "schema_version": 1,
                            "ready": False,
                            "summary": "CONFIRM_MISSING → create runtime/confirm/intent_real_001.json",
                            "actions": [
                                {
                                    "code": "CREATE_CONFIRM_FILE",
                                    "path": "runtime/confirm/intent_real_001.json",
                                }
                            ],
                            "armed": True,
                            "safe_mode": False,
                            "panic_stop": False,
                            "real_mode": "skeleton",
                            "intent_id": "intent_real_001",
                            "confirm": {
                                "status": "NEED_CONFIRM",
                                "source": None,
                                "details": {"intent_id": "intent_real_001"},
                            },
                            "blockers": [
                                {
                                    "code": "CONFIRM_MISSING",
                                    "severity": "BLOCK",
                                    "details": {"intent_id": "intent_real_001"},
                                }
                            ],
                        },
                    },
                )
            )

            services = CoreServices(clock=_DummyClock("2026-03-14T00:01:00+00:00"), storage=storage)
            svc = StatusService(services)
            res = svc.get_latest_snapshot()

            self.assertEqual(res.reason_code, "OK")
            self.assertIsNotNone(res.snapshot)

            st = res.snapshot.status
            surf = st["operator_attention_surface"]

            self.assertEqual(surf["status"], "ATTENTION")
            self.assertEqual(surf["focus_zone"], "SYSTEM")
            self.assertEqual(surf["priority"], "HIGH")
            self.assertEqual(surf["primary_reason_code"], "CONFIRM_MISSING")
            self.assertIn("REAL operator workflow", surf["headline"])
            self.assertIn("intent_real_001", surf["why_now"])
            self.assertIn("Operator Hints and System Status Summary", surf["recommended_operator_action"])

            self.assertEqual(
                surf["attention_targets"][:4],
                [
                    "OPERATOR_HINTS",
                    "SYSTEM_STATUS_SUMMARY",
                    "EXPLAIN",
                    "OPERATOR_STATUS_OVERVIEW",
                ],
            )
            self.assertEqual(
                surf["navigation_hints"][0],
                {
                    "target": "OPERATOR_HINTS",
                    "panel_key": "operator_hints",
                    "tab_key": "trades",
                    "tab_name": "Trades",
                    "panel_title": "Operator Hints",
                },
            )
            self.assertEqual(
                surf["primary_navigation_hint"],
                {
                    "target": "OPERATOR_HINTS",
                    "panel_key": "operator_hints",
                    "tab_key": "trades",
                    "tab_name": "Trades",
                    "panel_title": "Operator Hints",
                },
            )
            self.assertIn("real_operator_gate", surf["sources_checked"])
            self.assertIn("real_intent_chain", surf["sources_checked"])

            oes = st["operator_explain_summary"]
            self.assertEqual(oes["workflow_status"], "BLOCKED")
            self.assertEqual(oes["workflow_stage"], "CONFIRM")
            self.assertEqual(oes["workflow_intent_id"], "intent_real_001")
            self.assertEqual(oes["workflow_execution_status"], "NONE")
            self.assertEqual(oes["workflow_last_step_type"], "REAL_INTENT_EVALUATED")
            self.assertEqual(oes["workflow_blockers"], ["CONFIRM_MISSING"])
            self.assertEqual(
                oes["workflow_actions_preview"],
                ["CREATE_CONFIRM_FILE:runtime/confirm/intent_real_001.json"],
            )
            self.assertEqual(oes["workflow_checkpoint"], "WAIT_CONFIRM")
            self.assertEqual(oes["workflow_ready_for_execution"], False)
            self.assertEqual(
                oes["workflow_next_action"],
                "Create the manual confirm artifact for the active REAL intent before execution can proceed.",
            )
            self.assertEqual(oes["behavior_checkpoint"], "STABLE")
            self.assertEqual(oes["behavior_requires_attention"], False)
            self.assertIn("checkpoint=STABLE", oes["behavior_summary"])
            self.assertIn("workflow=BLOCKED/CONFIRM", oes["summary"])

            pc = st["performance_contracts"]
            self.assertEqual(pc["version"], 1)
            self.assertEqual(pc["status"], "DEGRADED")
            self.assertEqual(pc["contract_mode"], "RUNTIME_ENFORCEMENT")
            self.assertEqual(pc["checkpoint"], "SNAPSHOT_STALE")
            self.assertEqual(pc["enforcement_status"], "UNOBSERVABLE")
            self.assertEqual(pc["cold_start_contract_ok"], False)
            self.assertEqual(pc["memory_contract_ok"], False)
            self.assertEqual(pc["ui_fps_contract_ok"], False)
            self.assertEqual(pc["primary_reason_code"], "SNAPSHOT_STALE")

            self.assertIn("reason=CONFIRM_MISSING", surf["summary"])
            self.assertIn("targets=OPERATOR_HINTS,SYSTEM_STATUS_SUMMARY,EXPLAIN,OPERATOR_STATUS_OVERVIEW", surf["summary"])