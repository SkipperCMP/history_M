import unittest

from contracts.snapshots import CoreSnapshot
from scripts.ui_live import render_live_ui_from_snapshot


class TestUiLiveCliFlagsV0211(unittest.TestCase):
    def setUp(self) -> None:
        self.snap = CoreSnapshot(
            ts_utc="2026-01-01T00:00:00+00:00",
            status={
                "now_utc": "2026-01-01T00:00:00+00:00",
                "clock_source": "test",
                "events_count": 0,
                "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
                "policy_reason_registry": {
                    "version": 1,
                    "codes": {"POLICY_DENY_BY_DEFAULT": "Known action without explicit allow (deny-by-default)."},
                },
                "policy_trace_tail": [],
            },
        )

    def test_health_only(self):
        out = render_live_ui_from_snapshot(self.snap, mode="health")
        self.assertIn("=== MontrixBot :: Health ===", out)
        self.assertNotIn("=== MontrixBot :: Explain", out)

    def test_explain_only(self):
        out = render_live_ui_from_snapshot(self.snap, mode="explain")
        self.assertIn("=== MontrixBot :: Explain", out)
        self.assertNotIn("=== MontrixBot :: Health ===", out)

    def test_both(self):
        out = render_live_ui_from_snapshot(self.snap, mode="both")
        self.assertIn("=== MontrixBot :: Health ===", out)
        self.assertIn("=== MontrixBot :: Explain", out)
