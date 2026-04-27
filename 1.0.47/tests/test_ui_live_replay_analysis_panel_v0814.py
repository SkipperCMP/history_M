import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveReplayAnalysisPanelV0814(unittest.TestCase):
    def test_dashboard_includes_replay_analysis_panel(self):
        status = {
            "state_artifact_status": "OK",
            "replay_analysis": {
                "version": 1,
                "status": "MISMATCH",
                "replay_used": False,
                "investigation_ready": True,
                "summary": "status=MISMATCH replay_used=no readiness=READY compare=MISMATCH incident=MISMATCH diffs=decision_trace,positions focus=NORMAL",
                "primary_reason_code": "REPLAY_COMPARE_MISMATCH",
                "recommended_operator_action": "Inspect compare diffs and incident artifacts before trusting replay parity.",
                "latest_compare_status": "MISMATCH",
                "latest_incident_status": "MISMATCH",
                "latest_compare_diffs": ["decision_trace", "positions"],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-09T00:00:00+00:00", status=status))

        self.assertIn("### Replay Analysis", out)
        self.assertIn("=== MontrixBot :: Replay Analysis (read-only) ===", out)
        self.assertIn("status:                      MISMATCH", out)
        self.assertIn("replay_used:                 False", out)
        self.assertIn("investigation_ready:         True", out)
        self.assertIn("primary_reason_code:         REPLAY_COMPARE_MISMATCH", out)
        self.assertIn("latest_compare_status:       MISMATCH", out)
        self.assertIn("latest_incident_status:      MISMATCH", out)
        self.assertIn("latest_compare_diffs:        decision_trace, positions", out)
        self.assertIn(
            "recommended_operator_action: Inspect compare diffs and incident artifacts before trusting replay parity.",
            out,
        )
        self.assertIn(
            "summary:                     status=MISMATCH replay_used=no readiness=READY compare=MISMATCH incident=MISMATCH diffs=decision_trace,positions focus=NORMAL",
            out,
        )