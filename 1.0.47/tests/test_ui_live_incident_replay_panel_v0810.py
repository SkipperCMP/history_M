import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveIncidentReplayPanelV0810(unittest.TestCase):
    def test_dashboard_includes_incident_replay_panel(self):
        status = {
            "state_artifact_status": "OK",
            "incident_replay_readiness": {
                "version": 1,
                "status": "READY",
                "summary": "meta=1 events=1 trace=1 compare=1 incidents=1",
                "replays_dir_exists": True,
                "incidents_dir_exists": True,
                "replay_meta_count": 1,
                "replay_events_count": 1,
                "decision_trace_count": 1,
                "compare_report_count": 1,
                "incident_count": 1,
                "latest_compare_report": {
                    "name": "compare_run_a__run_b.json",
                    "status": "MISMATCH",
                    "compared_at_utc": "2026-03-08T00:00:10Z",
                    "strict_trace": False,
                    "diffs": ["decision_trace"],
                },
                "latest_incident": {
                    "name": "incident_replay_compare__run_a__run_b__20260308T000011Z.json",
                    "incident_kind": "replay_compare",
                    "status": "MISMATCH",
                    "created_at_utc": "2026-03-08T00:00:11Z",
                    "run_ids": ["run_a", "run_b"],
                },
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-08T00:00:00+00:00", status=status))

        self.assertIn("### Incident / Replay", out)
        self.assertIn("=== MontrixBot :: Incident / Replay (read-only) ===", out)
        self.assertIn("status:              READY", out)
        self.assertIn("summary:             meta=1 events=1 trace=1 compare=1 incidents=1", out)
        self.assertIn("replays_dir_exists:  True", out)
        self.assertIn("incidents_dir_exists:True", out)
        self.assertIn("artifacts:           meta=1 events=1 trace=1 compare=1 incidents=1", out)
        self.assertIn(
            "latest_compare:      compare_run_a__run_b.json status=MISMATCH at=2026-03-08T00:00:10Z diffs=decision_trace",
            out,
        )
        self.assertIn(
            "latest_incident:     incident_replay_compare__run_a__run_b__20260308T000011Z.json kind=replay_compare status=MISMATCH at=2026-03-08T00:00:11Z",
            out,
        )