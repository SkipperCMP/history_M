import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveSafeModeExplainPanelV0812(unittest.TestCase):
    def test_dashboard_includes_safe_mode_explain_panel(self):
        status = {
            "state_artifact_status": "OK",
            "safe_mode_explain": {
                "version": 1,
                "status": "DEGRADED",
                "summary": "status=DEGRADED primary=RISK_DATA_STALE signals=1 blockers=RISK_DATA_STALE",
                "primary_reason_code": "RISK_DATA_STALE",
                "primary_reason_text": "Market data is stale; re-arm only after freshness is restored.",
                "recommended_operator_action": "Verify market/risk inputs before re-arming REAL.",
                "reasons": [
                    {
                        "code": "RISK_DATA_STALE",
                        "text": "Market data is stale; re-arm only after freshness is restored.",
                        "severity": "HARD",
                        "count": 1,
                        "priority": 4,
                    }
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-09T00:00:00+00:00", status=status))

        self.assertIn("### SAFE MODE Explain", out)
        self.assertIn("=== MontrixBot :: SAFE MODE Explain (read-only) ===", out)
        self.assertIn("status:                     DEGRADED", out)
        self.assertIn(
            "summary:                    status=DEGRADED primary=RISK_DATA_STALE signals=1 blockers=RISK_DATA_STALE",
            out,
        )
        self.assertIn("primary_reason_code:        RISK_DATA_STALE", out)
        self.assertIn(
            "primary_reason_text:        Market data is stale; re-arm only after freshness is restored.",
            out,
        )
        self.assertIn(
            "recommended_operator_action:Verify market/risk inputs before re-arming REAL.",
            out,
        )
        self.assertIn(
            "- RISK_DATA_STALE severity=HARD count=1 priority=4 text=Market data is stale; re-arm only after freshness is restored.",
            out,
        )