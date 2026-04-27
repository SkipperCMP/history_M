import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveColdStartPanelV0811(unittest.TestCase):
    def test_dashboard_includes_cold_start_panel(self):
        status = {
            "state_artifact_status": "OK",
            "cold_start_diagnostics": {
                "version": 1,
                "status": "DEGRADED",
                "startup_path": "STATE_RESTORED",
                "summary": "path=STATE_RESTORED snapshot=no state=OK replay=no blockers=NO_SNAPSHOT",
                "primary_reason_code": "STATE_RESTORED",
                "snapshot_present": False,
                "state_present": True,
                "replay_used": False,
                "snapshot_artifact_status": None,
                "state_artifact_status": "OK",
                "blockers": ["NO_SNAPSHOT"],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-09T00:00:00+00:00", status=status))

        self.assertIn("### Cold Start", out)
        self.assertIn("=== MontrixBot :: Cold Start (read-only) ===", out)
        self.assertIn("status:                   DEGRADED", out)
        self.assertIn("startup_path:             STATE_RESTORED", out)
        self.assertIn(
            "summary:                  path=STATE_RESTORED snapshot=no state=OK replay=no blockers=NO_SNAPSHOT",
            out,
        )
        self.assertIn("primary_reason_code:      STATE_RESTORED", out)
        self.assertIn("snapshot_present:         False", out)
        self.assertIn("state_present:            True", out)
        self.assertIn("replay_used:              False", out)
        self.assertIn("snapshot_artifact_status: n/a", out)
        self.assertIn("state_artifact_status:    OK", out)
        self.assertIn("blockers:                 NO_SNAPSHOT", out)