import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import (
    render_live_dashboard,
    render_real_final_acceptance_panel,
)


class TestUiLiveRealFinalAcceptancePanelV1046(unittest.TestCase):
    def test_real_final_acceptance_panel_is_rendered(self):
        snap = CoreSnapshot(
            ts_utc="2026-03-29T12:00:00Z",
            status={
                "real_final_acceptance": {
                    "version": 1,
                    "status": "READY",
                    "release_line": "1.0.x",
                    "autonomous_trading_ready": True,
                    "strategy_scope": "SINGLE_REAL_STRATEGY",
                    "operator_mode": "AUTOTRADE",
                    "execution_mode": "skeleton",
                    "workflow_status": "READY_FOR_EXECUTION",
                    "execution_status": "NONE",
                    "operator_gate_ready": True,
                    "risk_reason_code": "RISK_OK",
                    "signaling_status": "READY",
                    "top_strategy_id": "rocket_2_anchors",
                    "performance_status": "OK",
                    "performance_checkpoint": "STABLE",
                    "latency_decision": "OK",
                    "latency_reason_code": "OK",
                    "batching_mode": "SERIAL_SINGLE_STRATEGY_V1",
                    "cancel_replace_mode": "EXPLICIT_REPLACE_CLOSE_ONLY",
                    "overload_protection_status": "OK",
                    "primary_reason_code": "FINAL_ACCEPTANCE_READY",
                    "recommended_operator_action": "Bounded autonomous REAL trading is ready for the single allowed strategy under current operator/risk/signaling constraints.",
                    "summary": "status=READY operator_mode=AUTOTRADE",
                    "sources_checked": [
                        "real_operator_gate",
                        "real_risk_execution_gate",
                        "real_operator_workflow",
                        "real_execution_attempt",
                        "real_strategy_operator_mode",
                        "strategy_signaling",
                        "performance_contracts",
                        "market_latency_summary",
                    ],
                }
            },
        )

        panel = render_real_final_acceptance_panel(snap)
        self.assertIn("=== MontrixBot :: REAL Final Acceptance (read-only) ===", panel)
        self.assertIn("status:                      READY", panel)
        self.assertIn("autonomous_trading_ready:    True", panel)
        self.assertIn("batching_mode:               SERIAL_SINGLE_STRATEGY_V1", panel)
        self.assertIn("cancel_replace_mode:         EXPLICIT_REPLACE_CLOSE_ONLY", panel)
        self.assertIn("overload_protection_status:  OK", panel)

        dashboard = render_live_dashboard(snap)
        self.assertIn("### REAL Final Acceptance", dashboard)
        self.assertIn("=== MontrixBot :: REAL Final Acceptance (read-only) ===", dashboard)