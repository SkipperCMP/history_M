import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveIncidentTimelinePanelV0816(unittest.TestCase):
    def test_dashboard_includes_incident_timeline_panel(self):
        status = {
            "state_artifact_status": "OK",
            "incident_timeline": {
                "version": 1,
                "status": "ATTENTION",
                "summary": "status=ATTENTION items=3 incident_active=yes replay_status=MISMATCH kinds=incident,compare_report,incident_mode",
                "primary_reason_code": "REPLAY_COMPARE_MISMATCH",
                "recommended_operator_action": "Inspect compare diffs and incident artifacts before trusting replay parity.",
                "item_count": 3,
                "items": [
                    {
                        "kind": "incident",
                        "ts_utc": "2026-03-10T00:00:11Z",
                        "status": "MISMATCH",
                        "title": "incident_replay_compare__run_a__run_b__20260310T000011Z.json",
                        "details": "replay_compare",
                    },
                    {
                        "kind": "compare_report",
                        "ts_utc": "2026-03-10T00:00:10Z",
                        "status": "MISMATCH",
                        "title": "compare_run_a__run_b.json",
                        "details": "decision_trace, positions",
                    },
                    {
                        "kind": "incident_mode",
                        "ts_utc": None,
                        "status": "ACTIVE",
                        "title": "Incident mode active",
                        "details": "REPLAY_COMPARE_MISMATCH",
                    },
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Incident Timeline", out)
        self.assertIn("=== MontrixBot :: Incident Timeline (read-only) ===", out)
        self.assertIn("status:                      ATTENTION", out)
        self.assertIn("item_count:                  3", out)
        self.assertIn("primary_reason_code:         REPLAY_COMPARE_MISMATCH", out)
        self.assertIn(
            "recommended_operator_action: Inspect compare diffs and incident artifacts before trusting replay parity.",
            out,
        )
        self.assertIn(
            "summary:                     status=ATTENTION items=3 incident_active=yes replay_status=MISMATCH kinds=incident,compare_report,incident_mode",
            out,
        )
        self.assertIn(
            "- [incident] 2026-03-10T00:00:11Z status=MISMATCH title=incident_replay_compare__run_a__run_b__20260310T000011Z.json details=replay_compare",
            out,
        )
        self.assertIn(
            "- [compare_report] 2026-03-10T00:00:10Z status=MISMATCH title=compare_run_a__run_b.json details=decision_trace, positions",
            out,
        )
        self.assertIn(
            "- [incident_mode] - status=ACTIVE title=Incident mode active details=REPLAY_COMPARE_MISMATCH",
            out,
        )