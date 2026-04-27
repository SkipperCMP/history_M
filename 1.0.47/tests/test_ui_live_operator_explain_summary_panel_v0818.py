import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveOperatorExplainSummaryPanelV0818(unittest.TestCase):
    def test_dashboard_includes_operator_explain_summary_panel(self):
        status = {
            "state_artifact_status": "OK",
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
                "summary": "status=DEGRADED checkpoint=SNAPSHOT_STALE contract_mode=RUNTIME_ENFORCEMENT snapshot=STALE explain_freshness=STALE monitoring=ATTENTION market=EMPTY enforcement_status=UNOBSERVABLE cold_start=NO memory=NO ui_fps=NO",
                "primary_reason_code": "SNAPSHOT_STALE",
                "recommended_operator_action": "Refresh runtime snapshot before trusting performance-facing operator diagnostics.",
                "sources_checked": [
                    "snapshot_freshness",
                    "explain_freshness",
                    "monitoring_state",
                    "market_chart_surface",
                ],
            },
            "position_recovery": {
                "version": 1,
                "status": "PARTIAL",
                "recovery_source": "REPLAY",
                "positions_detected": 2,
                "positions_recovered": 2,
                "recovery_confidence": "MEDIUM",
                "inconsistencies": [],
                "warnings": ["POSITIONS_RECONSTRUCTED_FROM_REPLAY"],
                "summary": "status=PARTIAL source=REPLAY detected=2 recovered=2 confidence=MEDIUM replay_status=READY inconsistencies=- warnings=POSITIONS_RECONSTRUCTED_FROM_REPLAY",
                "primary_reason_code": "POSITION_RECOVERY_PARTIAL_REPLAY",
                "recommended_operator_action": "Verify replay-reconstructed positions before trusting restart recovery.",
                "sources_checked": [
                    "cold_start_diagnostics",
                    "sim_positions_surface",
                    "replay_analysis",
                    "snapshot_artifact_status",
                    "state_artifact_status",
                ],
            },
            "recovery_wizard": {
                "version": 1,
                "status": "ATTENTION",
                "wizard_step": "VERIFY",
                "headline": "Positions require verification",
                "summary": "wizard=VERIFY pr_status=PARTIAL headline=Positions require verification next_steps=2",
                "primary_reason_code": "RECOVERY_PARTIAL",
                "recommended_operator_action": "Verify recovered positions before resuming operation.",
                "next_steps": [
                    "Review recovered positions",
                    "Validate exposure and PnL",
                ],
                "navigation_hints": ["sim_positions_surface", "position_recovery"],
                "sources_checked": ["position_recovery"],
            },
            "operator_explain_summary": {
                "version": 1,
                "status": "ATTENTION",
                "operator_priority": "HIGH",
                "requires_attention": True,
                "headline": "Operator attention required: REPLAY_COMPARE_MISMATCH.",
                "summary": "status=ATTENTION priority=HIGH focus=INCIDENT_REPLAY replay_status=MISMATCH incident_active=yes explain_consistency=CONSISTENT timeline_items=3 workflow=BLOCKED/CONFIRM",
                "primary_reason_code": "REPLAY_COMPARE_MISMATCH",
                "recommended_operator_action": "Inspect compare diffs and incident artifacts before trusting replay parity.",
                "workflow_status": "BLOCKED",
                "workflow_stage": "CONFIRM",
                "workflow_intent_id": "intent_real_001",
                "workflow_execution_status": "NONE",
                "workflow_last_step_type": "REAL_INTENT_EVALUATED",
                "workflow_blockers": ["CONFIRM_MISSING"],
                "workflow_actions_preview": ["CREATE_CONFIRM_FILE:runtime/confirm/intent_real_001.json"],
                "workflow_checkpoint": "WAIT_CONFIRM",
                "workflow_ready_for_execution": False,
                "workflow_next_action": "Create the manual confirm artifact for the active REAL intent before execution can proceed.",
                "behavior_checkpoint": "REPLAY_DRIFT",
                "behavior_requires_attention": True,
                "behavior_summary": "status=ATTENTION checkpoint=REPLAY_DRIFT replay_status=MISMATCH explain_consistency=CONSISTENT workflow_checkpoint=WAIT_CONFIRM execution_status=NONE",
                "sources": [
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
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Operator Explain Summary", out)
        self.assertIn("=== MontrixBot :: Operator Explain Summary (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("operator_priority:           HIGH", out)
        self.assertIn("requires_attention:          True", out)
        self.assertIn("headline:                    Operator attention required: REPLAY_COMPARE_MISMATCH.", out)
        self.assertIn("primary_reason_code:         REPLAY_COMPARE_MISMATCH", out)
        self.assertIn("workflow_status:             BLOCKED", out)
        self.assertIn("workflow_stage:              CONFIRM", out)
        self.assertIn("workflow_intent_id:          intent_real_001", out)
        self.assertIn("workflow_execution_status:   NONE", out)
        self.assertIn("workflow_last_step_type:     REAL_INTENT_EVALUATED", out)
        self.assertIn("workflow_blockers:           CONFIRM_MISSING", out)
        self.assertIn(
            "workflow_actions_preview:    CREATE_CONFIRM_FILE:runtime/confirm/intent_real_001.json",
            out,
        )
        self.assertIn("workflow_checkpoint:         WAIT_CONFIRM", out)
        self.assertIn("workflow_ready_for_execution:False", out)
        self.assertIn(
            "workflow_next_action:        Create the manual confirm artifact for the active REAL intent before execution can proceed.",
            out,
        )
        self.assertIn("behavior_checkpoint:         REPLAY_DRIFT", out)
        self.assertIn("behavior_requires_attention: True", out)
        self.assertIn(
            "behavior_summary:            status=ATTENTION checkpoint=REPLAY_DRIFT replay_status=MISMATCH explain_consistency=CONSISTENT workflow_checkpoint=WAIT_CONFIRM execution_status=NONE",
            out,
        )
        self.assertIn(
            "sources:                     operator_status_overview, replay_analysis, incident_mode, incident_timeline, explain_consistency, real_operator_gate, real_risk_execution_gate, real_operator_workflow, real_behavior_change_control, real_intent_chain, real_execution_attempt",
            out,
        )
        self.assertIn(
            "recommended_operator_action: Inspect compare diffs and incident artifacts before trusting replay parity.",
            out,
        )
        self.assertIn(
            "summary:                     status=ATTENTION priority=HIGH focus=INCIDENT_REPLAY replay_status=MISMATCH incident_active=yes explain_consistency=CONSISTENT timeline_items=3 workflow=BLOCKED/CONFIRM",
            out,
        )

        self.assertIn("### Performance Contracts", out)
        self.assertIn("=== MontrixBot :: Performance Contracts (read-only) ===", out)
        self.assertIn("status:                      DEGRADED", out)
        self.assertIn("contract_mode:               RUNTIME_ENFORCEMENT", out)
        self.assertIn("checkpoint:                  SNAPSHOT_STALE", out)
        self.assertIn("cold_start_budget_sec:       3", out)
        self.assertIn("ram_budget_mb:               200", out)
        self.assertIn("ui_fps_budget:               30", out)
        self.assertIn("enforcement_status:          UNOBSERVABLE", out)
        self.assertIn("cold_start_contract_ok:      False", out)
        self.assertIn("memory_contract_ok:          False", out)
        self.assertIn("ui_fps_contract_ok:          False", out)
        self.assertIn("enforcement_summary:         enforcement_status=UNOBSERVABLE cold_start=NO memory=NO ui_fps=NO", out)
        self.assertIn("primary_reason_code:         SNAPSHOT_STALE", out)

        self.assertIn("### Position Recovery", out)
        self.assertIn("=== MontrixBot :: Position Recovery (read-only) ===", out)
        self.assertIn("status:                      PARTIAL", out)
        self.assertIn("recovery_source:             REPLAY", out)
        self.assertIn("positions_detected:          2", out)
        self.assertIn("positions_recovered:         2", out)
        self.assertIn("recovery_confidence:         MEDIUM", out)
        self.assertIn("warnings:                    POSITIONS_RECONSTRUCTED_FROM_REPLAY", out)
        self.assertIn("primary_reason_code:         POSITION_RECOVERY_PARTIAL_REPLAY", out)

        self.assertIn("### Recovery Wizard", out)
        self.assertIn("=== MontrixBot :: Recovery Wizard (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("wizard_step:                 VERIFY", out)
        self.assertIn("headline:                    Positions require verification", out)
        self.assertIn("next_steps:                  Review recovered positions | Validate exposure and PnL", out)
        self.assertIn("navigation_hints:            sim_positions_surface, position_recovery", out)
        self.assertIn("primary_reason_code:         RECOVERY_PARTIAL", out)