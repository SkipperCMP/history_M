import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveIncidentModePanelV0815(unittest.TestCase):
    def test_dashboard_includes_incident_mode_panel(self):
        status = {
            "state_artifact_status": "OK",
            "incident_mode": {
                "version": 1,
                "status": "ACTIVE",
                "active": True,
                "trigger": "REPLAY_COMPARE_MISMATCH",
                "summary": "status=ACTIVE active=yes trigger=REPLAY_COMPARE_MISMATCH readiness=READY replay_status=MISMATCH focus=INCIDENT_REPLAY incident=MISMATCH",
                "primary_reason_code": "REPLAY_COMPARE_MISMATCH",
                "recommended_operator_action": "Inspect compare diffs and incident artifacts before trusting replay parity.",
                "investigation_ready": True,
                "runtime_effect": "NONE",
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-10T00:00:00+00:00", status=status))

        self.assertIn("### Incident Mode", out)
        self.assertIn("=== MontrixBot :: Incident Mode (read-only) ===", out)
        self.assertIn("status:                      ACTIVE", out)
        self.assertIn("active:                      True", out)
        self.assertIn("trigger:                     REPLAY_COMPARE_MISMATCH", out)
        self.assertIn("primary_reason_code:         REPLAY_COMPARE_MISMATCH", out)
        self.assertIn("investigation_ready:         True", out)
        self.assertIn("runtime_effect:              NONE", out)
        self.assertIn(
            "recommended_operator_action: Inspect compare diffs and incident artifacts before trusting replay parity.",
            out,
        )
        self.assertIn(
            "summary:                     status=ACTIVE active=yes trigger=REPLAY_COMPARE_MISMATCH readiness=READY replay_status=MISMATCH focus=INCIDENT_REPLAY incident=MISMATCH",
            out,
        )