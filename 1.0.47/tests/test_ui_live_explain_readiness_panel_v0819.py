import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveExplainReadinessPanelV0819(unittest.TestCase):
    def test_dashboard_includes_explain_readiness_panel(self):
        status = {
            "state_artifact_status": "OK",
            "explain_readiness": {
                "version": 1,
                "status": "ATTENTION",
                "ready": True,
                "coverage_ratio": "9/9",
                "missing_surfaces": [],
                "summary": "status=ATTENTION ready=yes coverage=9/9 missing=0 consistency=CONSISTENT operator_summary=ATTENTION",
                "primary_reason_code": "REPLAY_COMPARE_MISMATCH",
                "recommended_operator_action": "Inspect compare diffs and incident artifacts before trusting replay parity.",
                "surfaces_checked": [
                    "safe_mode_explain",
                    "cold_start_diagnostics",
                    "incident_replay_readiness",
                    "operator_status_overview",
                    "replay_analysis",
                    "incident_mode",
                    "incident_timeline",
                    "explain_consistency",
                    "operator_explain_summary",
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Explain Readiness", out)
        self.assertIn("=== MontrixBot :: Explain Readiness (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("ready:                       True", out)
        self.assertIn("coverage_ratio:              9/9", out)
        self.assertIn("primary_reason_code:         REPLAY_COMPARE_MISMATCH", out)
        self.assertIn("missing_surfaces:            -", out)
        self.assertIn(
            "surfaces_checked:            safe_mode_explain, cold_start_diagnostics, incident_replay_readiness, operator_status_overview, replay_analysis, incident_mode, incident_timeline, explain_consistency, operator_explain_summary",
            out,
        )
        self.assertIn(
            "recommended_operator_action: Inspect compare diffs and incident artifacts before trusting replay parity.",
            out,
        )
        self.assertIn(
            "summary:                     status=ATTENTION ready=yes coverage=9/9 missing=0 consistency=CONSISTENT operator_summary=ATTENTION",
            out,
        )