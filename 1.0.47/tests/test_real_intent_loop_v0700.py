import unittest

from real.intent_loop import create_intent, evaluate_intent


class TestRealIntentLoopV0700(unittest.TestCase):
    def test_intent_id_deterministic(self):
        a = create_intent(
            ts_utc="2026-03-04T00:00:00+00:00",
            strategy_id="rocket_2_anchors",
            action="OPEN",
            params={"symbol": "BTCUSDT", "qty": 0.001, "order_type": "MARKET"},
        )
        b = create_intent(
            ts_utc="2026-03-04T00:00:00+00:00",
            strategy_id="rocket_2_anchors",
            action="OPEN",
            params={"order_type": "MARKET", "qty": 0.001, "symbol": "BTCUSDT"},
        )
        # Same semantic seed => same canonical hash => same id
        self.assertEqual(a.intent_id, b.intent_id)

    def test_safe_mode_denies(self):
        it = create_intent(
            ts_utc="2026-03-04T00:00:00+00:00",
            strategy_id="rocket_2_anchors",
            action="OPEN",
            params={"symbol": "BTCUSDT"},
        )
        ev = evaluate_intent(
            intent=it,
            safe_mode=True,
            policy_allowed=True,
            armed=True,
            manual_confirm=True,
        )
        self.assertEqual(ev.stage, "DENIED")
        self.assertEqual(ev.reason_code, "SAFE_MODE")
        self.assertEqual(ev.allowed, False)

    def test_lifecycle_need_arm_then_confirm_then_ready(self):
        it = create_intent(
            ts_utc="2026-03-04T00:00:00+00:00",
            strategy_id="rocket_2_anchors",
            action="OPEN",
            params={"symbol": "BTCUSDT"},
        )

        ev = evaluate_intent(intent=it, safe_mode=False, policy_allowed=True, armed=False, manual_confirm=False)
        self.assertEqual(ev.stage, "NEED_ARM")
        self.assertEqual(ev.reason_code, "ARMING_REQUIRED")

        ev = evaluate_intent(intent=it, safe_mode=False, policy_allowed=True, armed=True, manual_confirm=False)
        self.assertEqual(ev.stage, "NEED_CONFIRM")
        self.assertEqual(ev.reason_code, "MANUAL_CONFIRM_REQUIRED")

        ev = evaluate_intent(intent=it, safe_mode=False, policy_allowed=True, armed=True, manual_confirm=True)
        self.assertEqual(ev.stage, "READY")
        self.assertEqual(ev.reason_code, "READY")
        self.assertEqual(ev.allowed, True)


    def test_only_one_real_strategy_is_allowed(self):
        with self.assertRaises(ValueError) as ctx:
            create_intent(
                ts_utc="2026-03-04T00:00:00+00:00",
                strategy_id="threshold_price",
                action="OPEN",
                params={"symbol": "BTCUSDT"},
            )
        self.assertIn("REAL_STRATEGY_NOT_ALLOWED", str(ctx.exception))
        self.assertIn("rocket_2_anchors", str(ctx.exception))

    def test_autotrade_ready_without_manual_confirm_for_allowed_strategy(self):
        it = create_intent(
            ts_utc="2026-03-04T00:00:00+00:00",
            strategy_id="rocket_2_anchors",
            action="OPEN",
            params={"symbol": "BTCUSDT"},
        )

        ev = evaluate_intent(
            intent=it,
            safe_mode=False,
            policy_allowed=True,
            armed=True,
            manual_confirm=False,
            autotrade_enabled=True,
        )
        self.assertEqual(ev.stage, "READY")
        self.assertEqual(ev.reason_code, "AUTOTRADE_READY")
        self.assertEqual(ev.allowed, True)
        self.assertEqual(ev.manual_confirm, False)