import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveOperatorStatusOverviewPanelV0813(unittest.TestCase):
    def test_dashboard_includes_operator_status_overview_panel(self):
        status = {
            "state_artifact_status": "OK",
            "operator_status_overview": {
                "version": 1,
                "status": "DEGRADED",
                "focus_area": "SAFE_MODE",
                "summary": "status=DEGRADED focus=SAFE_MODE primary=RISK_DATA_STALE safe_mode=DEGRADED cold_start=READY replay=UNAVAILABLE blockers=SAFE_MODE_ON",
                "headline": "SAFE MODE requires operator attention.",
                "primary_reason_code": "RISK_DATA_STALE",
                "recommended_operator_action": "Verify market/risk inputs before re-arming REAL.",
                "active_blockers": ["SAFE_MODE_ON"],
                "requires_operator_attention": True,
                "snapshot_freshness": "FRESH",
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-09T00:00:00+00:00", status=status))

        self.assertIn("### Operator Status Overview", out)
        self.assertIn("=== MontrixBot :: Operator Status Overview (read-only) ===", out)
        self.assertIn("status:                      DEGRADED", out)
        self.assertIn("focus_area:                  SAFE_MODE", out)
        self.assertIn("headline:                    SAFE MODE requires operator attention.", out)
        self.assertIn("primary_reason_code:         RISK_DATA_STALE", out)
        self.assertIn(
            "recommended_operator_action: Verify market/risk inputs before re-arming REAL.",
            out,
        )
        self.assertIn("requires_operator_attention: True", out)
        self.assertIn("snapshot_freshness:          FRESH", out)
        self.assertIn("active_blockers:             SAFE_MODE_ON", out)
        self.assertIn(
            "summary:                     status=DEGRADED focus=SAFE_MODE primary=RISK_DATA_STALE safe_mode=DEGRADED cold_start=READY replay=UNAVAILABLE blockers=SAFE_MODE_ON",
            out,
        )