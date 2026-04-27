import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveExplainFreshnessPanelV0823(unittest.TestCase):
    def test_dashboard_includes_explain_freshness_panel(self):
        status = {
            "state_artifact_status": "OK",
            "explain_freshness": {
                "version": 1,
                "status": "STALE",
                "snapshot_age_sec": 60,
                "snapshot_age_bucket": "STALE",
                "latest_signal_age_sec": 2,
                "latest_signal_age_bucket": "FRESH",
                "summary": "status=STALE snapshot_age=60 snapshot_bucket=STALE latest_signal_age=2 latest_signal_bucket=FRESH readiness=READY",
                "primary_reason_code": "SNAPSHOT_STALE",
                "recommended_operator_action": "Refresh snapshot before trusting operator-facing explain diagnostics.",
                "sources_checked": [
                    "snapshot_age_bucket",
                    "snapshot_age_sec",
                    "sim_strategy_tail",
                    "explain_readiness",
                    "snapshot_ts_utc",
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Explain Freshness", out)
        self.assertIn("=== MontrixBot :: Explain Freshness (read-only) ===", out)
        self.assertIn("status:                      STALE", out)
        self.assertIn("snapshot_age_sec:            60", out)
        self.assertIn("snapshot_age_bucket:         STALE", out)
        self.assertIn("latest_signal_age_sec:       2", out)
        self.assertIn("latest_signal_age_bucket:    FRESH", out)
        self.assertIn("primary_reason_code:         SNAPSHOT_STALE", out)
        self.assertIn(
            "recommended_operator_action: Refresh snapshot before trusting operator-facing explain diagnostics.",
            out,
        )
        self.assertIn(
            "summary:                     status=STALE snapshot_age=60 snapshot_bucket=STALE latest_signal_age=2 latest_signal_bucket=FRESH readiness=READY",
            out,
        )