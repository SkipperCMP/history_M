import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveExplainCompletenessPanelV0820(unittest.TestCase):
    def test_dashboard_includes_explain_completeness_panel(self):
        status = {
            "state_artifact_status": "OK",
            "explain_completeness": {
                "version": 1,
                "status": "ATTENTION",
                "coverage_ratio": "4/5",
                "missing_dimensions": ["position_sizing_reason"],
                "summary": "status=ATTENTION coverage=4/5 missing=1 readiness=READY last_signal_reason=SIM_STRATEGY_SIGNAL_PRESENT",
                "primary_reason_code": "EXPLAIN_DIMENSIONS_MISSING",
                "recommended_operator_action": "Review missing explain dimensions before trusting operator-facing explain completeness.",
                "dimensions_checked": [
                    "signal_reason",
                    "strategy_selection_reason",
                    "risk_denial_reason",
                    "position_sizing_reason",
                    "policy_gate_reason",
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Explain Completeness", out)
        self.assertIn("=== MontrixBot :: Explain Completeness (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("coverage_ratio:              4/5", out)
        self.assertIn("primary_reason_code:         EXPLAIN_DIMENSIONS_MISSING", out)
        self.assertIn("missing_dimensions:          position_sizing_reason", out)
        self.assertIn(
            "dimensions_checked:          signal_reason, strategy_selection_reason, risk_denial_reason, position_sizing_reason, policy_gate_reason",
            out,
        )
        self.assertIn(
            "recommended_operator_action: Review missing explain dimensions before trusting operator-facing explain completeness.",
            out,
        )
        self.assertIn(
            "summary:                     status=ATTENTION coverage=4/5 missing=1 readiness=READY last_signal_reason=SIM_STRATEGY_SIGNAL_PRESENT",
            out,
        )