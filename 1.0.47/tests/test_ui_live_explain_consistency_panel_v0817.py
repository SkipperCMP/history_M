import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveExplainConsistencyPanelV0817(unittest.TestCase):
    def test_dashboard_includes_explain_consistency_panel(self):
        status = {
            "state_artifact_status": "OK",
            "explain_consistency": {
                "version": 1,
                "status": "ATTENTION",
                "summary": "status=ATTENTION issues=1 replay_status=UNAVAILABLE incident_active=no safe_mode=DEGRADED focus=SAFE_MODE irr=UNAVAILABLE",
                "primary_reason_code": "REPLAY_USED_WITHOUT_ARTIFACTS",
                "recommended_operator_action": "Review explain surfaces for consistency before trusting operator diagnostics: REPLAY_USED_WITHOUT_ARTIFACTS.",
                "issue_count": 1,
                "issues": ["REPLAY_USED_WITHOUT_ARTIFACTS"],
                "surfaces_checked": [
                    "safe_mode_explain",
                    "operator_status_overview",
                    "incident_replay_readiness",
                    "replay_analysis",
                    "incident_mode",
                    "incident_timeline",
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Explain Consistency", out)
        self.assertIn("=== MontrixBot :: Explain Consistency (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("issue_count:                 1", out)
        self.assertIn("primary_reason_code:         REPLAY_USED_WITHOUT_ARTIFACTS", out)
        self.assertIn("issues:                      REPLAY_USED_WITHOUT_ARTIFACTS", out)
        self.assertIn(
            "surfaces_checked:            safe_mode_explain, operator_status_overview, incident_replay_readiness, replay_analysis, incident_mode, incident_timeline",
            out,
        )
        self.assertIn(
            "recommended_operator_action: Review explain surfaces for consistency before trusting operator diagnostics: REPLAY_USED_WITHOUT_ARTIFACTS.",
            out,
        )
        self.assertIn(
            "summary:                     status=ATTENTION issues=1 replay_status=UNAVAILABLE incident_active=no safe_mode=DEGRADED focus=SAFE_MODE irr=UNAVAILABLE",
            out,
        )