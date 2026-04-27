import unittest

from real.intent_loop import create_intent, evaluate_intent_from_status


class TestRealSafeModeWiringV0703(unittest.TestCase):
    def test_safe_mode_v2_degraded_denies(self):
        intent = create_intent(
            ts_utc="2026-03-04T00:00:00+00:00",
            strategy_id="rocket_2_anchors",
            action="OPEN",
            params={"symbol": "BTCUSDT"},
        )

        status = {
            "safe_mode_v2": {"status": "DEGRADED"}
        }

        ev = evaluate_intent_from_status(
            intent=intent,
            status=status,
            policy_allowed=True,
            armed=True,
            manual_confirm=True,
        )

        self.assertEqual(ev.stage, "DENIED")
        self.assertEqual(ev.reason_code, "SAFE_MODE")
        self.assertTrue(ev.safe_mode)