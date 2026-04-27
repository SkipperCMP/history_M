import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.explain_panel import render_explain_panel


class TestUiExplainPanelV028(unittest.TestCase):
    def test_explain_compact_and_trimming(self):
        status = {
            "policy_last_decision": {
                "decision": "DENY",
                "reason_code": "POLICY_DENY_BY_DEFAULT",
            },
            "policy_reason_registry": {
                "version": 1,
                "codes": {
                    "POLICY_DENY_BY_DEFAULT": "Known action without explicit allow (deny-by-default).",
                },
            },
            "policy_trace_tail": [
                {
                    "action": "REAL_EXECUTE",
                    "initiator": "system",
                    "decision": "DENY",
                    "reason_code": "POLICY_DENY_BY_DEFAULT",
                }
            ]
            + [
                {
                    "action": "A" * 500,
                    "initiator": "I" * 500,
                    "decision": "DENY",
                    "reason_code": "POLICY_DENY_BY_DEFAULT",
                }
                for _ in range(30)
            ],
        }
        out = render_explain_panel(CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status))

        self.assertIn("=== MontrixBot :: Explain (read-only) ===", out)
        self.assertIn("policy_reason_code:", out)
        self.assertIn("POLICY_DENY_BY_DEFAULT", out)
        self.assertIn("deny-by-default", out)
        # compact tail metadata
        self.assertIn("--- Policy trace tail (compact) ---", out)
        self.assertIn("items_total:", out)
        self.assertIn("items_shown:", out)
        # trimming marker should appear for huge fields
        self.assertIn("…", out)

    def test_explain_renders_operator_gate_blockers_detail(self):
        status = {
            "real_operator_workflow": {
                "version": 1,
                "status": "WAIT_EXECUTE_PERMIT",
                "intent_id": None,
                "confirm_status": "READY",
                "execution_permit_status": "NEED_EXECUTE_PERMIT",
                "operator_gate_ready": False,
                "risk_gate_ready": False,
                "execution_status": "NONE",
                "blockers": ["EXECUTE_PERMIT_MISSING"],
                "next_action": "Create the execution-permit artifact for the active REAL intent before execution can proceed.",
            },
            "real_behavior_change_control": {
                "version": 1,
                "status": "ATTENTION",
                "checkpoint": "EXECUTION_PATH_DRIFT",
                "requires_attention": True,
                "summary": "status=ATTENTION checkpoint=EXECUTION_PATH_DRIFT replay_status=UNAVAILABLE explain_consistency=CONSISTENT workflow_checkpoint=WAIT_OPERATOR_GATE execution_status=REQUESTED",
                "primary_reason_code": "EXECUTION_PATH_DRIFT",
                "recommended_operator_action": "Review REAL execution attempt artifacts because execution status changed outside the expected workflow checkpoint.",
                "sources_checked": ["replay_analysis", "explain_consistency", "real_operator_workflow", "real_execution_attempt"],
            },
            "position_recovery": {
                "version": 1,
                "status": "INCONSISTENT",
                "recovery_source": "NONE",
                "positions_detected": 1,
                "positions_recovered": 0,
                "recovery_confidence": "LOW",
                "inconsistencies": ["STATE_INCOMPATIBLE"],
                "warnings": [],
                "summary": "status=INCONSISTENT source=NONE detected=1 recovered=0 confidence=LOW replay_status=UNAVAILABLE inconsistencies=STATE_INCOMPATIBLE warnings=-",
                "primary_reason_code": "STATE_INCOMPATIBLE",
                "recommended_operator_action": "Investigate recovery inputs before trusting restored positions after restart.",
                "sources_checked": ["cold_start_diagnostics", "sim_positions_surface", "replay_analysis", "snapshot_artifact_status", "state_artifact_status"],
            },
            "recovery_wizard": {
                "version": 1,
                "status": "BLOCKED",
                "wizard_step": "INVESTIGATE",
                "headline": "Recovery inconsistency detected",
                "summary": "wizard=INVESTIGATE pr_status=INCONSISTENT headline=Recovery inconsistency detected next_steps=2",
                "primary_reason_code": "RECOVERY_INCONSISTENT",
                "recommended_operator_action": "Investigate recovery inconsistency before taking action.",
                "next_steps": ["Check snapshot/state mismatch", "Inspect replay analysis"],
                "navigation_hints": ["position_recovery", "replay_analysis", "cold_start_diagnostics"],
                "sources_checked": ["position_recovery"],
            },
            "performance_contracts": {
                "version": 1,
                "status": "DEGRADED",
                "contract_mode": "RUNTIME_ENFORCEMENT",
                "checkpoint": "SNAPSHOT_STALE",
                "requires_attention": True,
                "cold_start_budget_sec": 3,
                "ram_budget_mb": 200,
                "ui_fps_budget": 30,
                "enforcement_status": "UNOBSERVABLE",
                "cold_start_contract_ok": False,
                "memory_contract_ok": False,
                "ui_fps_contract_ok": False,
                "enforcement_summary": "enforcement_status=UNOBSERVABLE cold_start=NO memory=NO ui_fps=NO",
                "summary": "status=DEGRADED checkpoint=SNAPSHOT_STALE contract_mode=RUNTIME_ENFORCEMENT snapshot=STALE explain_freshness=ATTENTION monitoring=ATTENTION market=EMPTY enforcement_status=UNOBSERVABLE cold_start=NO memory=NO ui_fps=NO",
                "primary_reason_code": "SNAPSHOT_STALE",
                "recommended_operator_action": "Refresh runtime snapshot before trusting performance-facing operator diagnostics.",
                "sources_checked": ["snapshot_freshness", "explain_freshness", "monitoring_state", "market_chart_surface"],
            },
            "real_execution_attempt": {
                "version": 1,
                "status": "REQUESTED",
                "ts_utc": None,
                "intent_id": None,
                "command_id": None,
                "allowed": None,
                "decision": "n/a",
                "reason_code": "n/a",
                "details": {},
            },
            "real_operator_gate": {
                "version": 1,
                "schema_version": 1,
                "ready": False,
                "armed": False,
                "safe_mode": True,
                "panic_stop": False,
                "real_mode": "",
                "intent_id": None,
                "confirm": {"status": "EMPTY", "source": None, "details": {}},
                "blockers": [
                    {"code": "SAFE_MODE_ON", "severity": "BLOCK", "details": {}},
                    {"code": "NOT_ARMED", "severity": "BLOCK", "details": {}},
                    {
                        "code": "REAL_MODE_NOT_CONTROLLED_REAL",
                        "severity": "BLOCK",
                        "details": {"real_mode": "", "expected": "skeleton|binance_spot"},
                    },
                ],
            }
        }
        # Use a large max_line_len to avoid trimming the operator-gate line; this test asserts
        # detailed formatting, not the trimming behavior.
        out = render_explain_panel(
            CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status),
            max_line_len=1000,
        )

        self.assertIn("real_operator_gate:", out)
        self.assertIn("blockers_detail=", out)
        self.assertIn("summary=", out)
        self.assertIn("real_operator_workflow_v1", out)
        self.assertIn("exec_permit=NEED_EXECUTE_PERMIT", out)
        self.assertIn("real_behavior_change_control_v1", out)
        self.assertIn("performance_contracts_v1", out)
        self.assertIn("enforcement=UNOBSERVABLE", out)
        self.assertIn("position_recovery_v1", out)
        self.assertIn("reason=STATE_INCOMPATIBLE", out)
        self.assertIn("recovery_wizard_v1", out)
        self.assertIn("reason=RECOVERY_INCONSISTENT", out)
        self.assertIn("real_execution_attempt", out)
        self.assertIn("status=REQUESTED", out)
        # The detailed rendering must include key fields for REAL_MODE_NOT_CONTROLLED_REAL.
        self.assertIn("REAL_MODE_NOT_CONTROLLED_REAL(BLOCK", out)
        self.assertIn("expected=skeleton|binance_spot", out)