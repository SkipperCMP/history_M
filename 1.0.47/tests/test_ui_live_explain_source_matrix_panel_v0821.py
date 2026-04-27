import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveExplainSourceMatrixPanelV0821(unittest.TestCase):
    def test_dashboard_includes_explain_source_matrix_panel(self):
        status = {
            "state_artifact_status": "OK",
            "explain_source_matrix": {
                "version": 1,
                "status": "ATTENTION",
                "coverage_ratio": "11/11",
                "missing_sources": [],
                "summary": "status=ATTENTION coverage=11/11 missing=0 readiness=READY completeness=ATTENTION",
                "primary_reason_code": "EXPLAIN_DIMENSIONS_MISSING",
                "recommended_operator_action": "Review missing explain dimensions before trusting operator-facing explain completeness.",
                "sources_checked": [
                    "safe_mode_explain",
                    "cold_start_diagnostics",
                    "incident_replay_readiness",
                    "operator_status_overview",
                    "replay_analysis",
                    "incident_mode",
                    "incident_timeline",
                    "explain_consistency",
                    "operator_explain_summary",
                    "explain_readiness",
                    "explain_completeness",
                ],
                "source_statuses": {
                    "safe_mode_explain": "OK",
                    "cold_start_diagnostics": "READY",
                    "incident_replay_readiness": "READY",
                    "operator_status_overview": "OK",
                    "replay_analysis": "OK",
                    "incident_mode": "INACTIVE",
                    "incident_timeline": "OK",
                    "explain_consistency": "CONSISTENT",
                    "operator_explain_summary": "OK",
                    "explain_readiness": "READY",
                    "explain_completeness": "ATTENTION",
                },
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Explain Source Matrix", out)
        self.assertIn("=== MontrixBot :: Explain Source Matrix (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("coverage_ratio:              11/11", out)
        self.assertIn("primary_reason_code:         EXPLAIN_DIMENSIONS_MISSING", out)
        self.assertIn("missing_sources:             -", out)
        self.assertIn(
            "recommended_operator_action: Review missing explain dimensions before trusting operator-facing explain completeness.",
            out,
        )
        self.assertIn(
            "summary:                     status=ATTENTION coverage=11/11 missing=0 readiness=READY completeness=ATTENTION",
            out,
        )
        self.assertIn("explain_readiness=READY", out)
        self.assertIn("explain_completeness=ATTENTION", out)