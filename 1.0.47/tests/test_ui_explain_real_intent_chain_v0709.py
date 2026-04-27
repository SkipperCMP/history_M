import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.explain_panel import render_explain_panel


class TestUiExplainRealIntentChainV0709(unittest.TestCase):
    def test_explain_panel_renders_real_intent_chain(self):
        status = {
            "real_intent_chain": {
                "version": 1,
                "status": "OK",
                "intent_id": "intent_abc",
                "steps": [
                    {"ts_utc": "2026-03-05T00:00:00+00:00", "type": "REAL_INTENT_CREATED", "reason_code": "OK", "note": None},
                    {"ts_utc": "2026-03-05T00:00:00+00:00", "type": "REAL_INTENT_EVALUATED", "reason_code": "OK", "note": "stage=READY allowed=True"},
                    {"ts_utc": "2026-03-05T00:00:00+00:00", "type": "REAL_INTENT_CONFIRMED", "reason_code": "OK", "note": "manual_confirm_source=token"},
                    {"ts_utc": "2026-03-05T00:00:00+00:00", "type": "REAL_EXECUTION_REQUESTED", "reason_code": "OK", "note": "action=BUY initiator=human"},
                    {"ts_utc": "2026-03-05T00:00:00+00:00", "type": "REAL_EXECUTION_DECIDED", "reason_code": "SAFE_MODE_OBSERVABILITY_ONLY", "note": "allowed=False status=DENY"},
                ],
            }
        }

        out = render_explain_panel(CoreSnapshot(ts_utc="2026-03-05T00:00:00+00:00", status=status))

        # 0.7.10: explicit REAL/SIM separation in Explain Panel.
        self.assertIn("=== REAL (execution & policy) ===", out)
        self.assertIn("=== SIM (analytics) ===", out)

        self.assertIn("--- REAL intent chain (from snapshot.status) ---", out)
        self.assertIn("intent_abc", out)
        self.assertIn("REAL_INTENT_CREATED", out)
        self.assertIn("REAL_EXECUTION_DECIDED", out)
        self.assertIn("SAFE_MODE_OBSERVABILITY_ONLY", out)

        # SIM header should remain present even if SIM tail is empty (read-only UI contract).
        self.assertIn("--- SIM Strategy Sandbox (from snapshot.status) ---", out)