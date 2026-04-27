import unittest

from real.intent_loop import create_intent


class TestRealIntentContractV1038(unittest.TestCase):
    def test_create_intent_populates_first_class_correlation_fields(self):
        intent = create_intent(
            ts_utc="2026-03-28T12:00:00Z",
            strategy_id="rocket_2_anchors",
            action="OPEN",
            params={
                "instance_id": "inst-1",
                "leg_id": "rocket",
                "order_role": "ENTRY",
                "restart_reconcile": True,
                "origin_state": "TRIPLE_FORMED",
            },
            explain={"source": "test"},
        )

        self.assertEqual(intent.instance_id, "inst-1")
        self.assertEqual(intent.leg_id, "rocket")
        self.assertEqual(intent.order_role, "ENTRY")
        self.assertTrue(intent.restart_reconcile)
        self.assertEqual(intent.origin_state, "TRIPLE_FORMED")