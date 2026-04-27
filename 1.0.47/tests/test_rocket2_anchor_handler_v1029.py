import tempfile
import unittest

from real.strategy_state_store import load_instance_state
from real.strategies.rocket2_anchor_handler import produce_rocket2_intent


class TestRocket2AnchorHandlerV1029(unittest.TestCase):
    def test_open_creates_instance_state_and_enriches_intent(self):
        with tempfile.TemporaryDirectory() as td:
            intent = produce_rocket2_intent(
                ts_utc="2026-03-27T20:00:00Z",
                runtime_root=td,
                status={
                    "safe_mode_v2": {"status": "NORMAL"},
                    "real_strategy_signal": {
                        "action": "OPEN",
                        "params": {
                            "symbols": {
                                "rocket": "ETHUSDT",
                                "anchor_a": "BTCUSDT",
                                "anchor_b": "BNBUSDT",
                            }
                        },
                    },
                },
            )

            self.assertIsNotNone(intent)
            self.assertEqual(intent.strategy_id, "rocket_2_anchors")
            self.assertEqual(intent.params["origin_state"], "TRIPLE_FORMED")
            self.assertEqual(intent.params["target_state"], "ENTERING")

            instance_id = intent.params["instance_id"]
            self.assertTrue(str(instance_id).startswith("r2a_"))

            stored = load_instance_state(td, instance_id)
            self.assertIsNotNone(stored)
            self.assertEqual(stored.strategy_id, "rocket_2_anchors")
            self.assertEqual(stored.state, "ENTERING")
            self.assertEqual(stored.symbols["rocket"], "ETHUSDT")
            self.assertEqual(stored.target_weights["rocket"], 0.2)
            self.assertEqual(stored.target_weights["anchor_a"], 0.4)
            self.assertEqual(stored.target_weights["anchor_b"], 0.4)
            self.assertEqual(len(stored.protective_orders), 6)
            self.assertEqual(stored.protective_orders[0].protective_role, "STOP")
            self.assertEqual(stored.protective_orders[1].protective_role, "TP")

    def test_close_reuses_existing_instance(self):
        with tempfile.TemporaryDirectory() as td:
            opened = produce_rocket2_intent(
                ts_utc="2026-03-27T20:00:00Z",
                runtime_root=td,
                status={
                    "safe_mode_v2": {"status": "NORMAL"},
                    "real_strategy_signal": {
                        "action": "OPEN",
                        "params": {
                            "symbols": {
                                "rocket": "ETHUSDT",
                                "anchor_a": "BTCUSDT",
                                "anchor_b": "BNBUSDT",
                            }
                        },
                    },
                },
            )
            self.assertIsNotNone(opened)

            closed = produce_rocket2_intent(
                ts_utc="2026-03-27T20:05:00Z",
                runtime_root=td,
                status={
                    "safe_mode_v2": {"status": "NORMAL"},
                    "real_strategy_signal": {
                        "action": "CLOSE",
                        "instance_id": opened.params["instance_id"],
                        "params": {
                            "instance_id": opened.params["instance_id"],
                        },
                    },
                },
            )

            self.assertIsNotNone(closed)
            self.assertEqual(closed.params["instance_id"], opened.params["instance_id"])
            self.assertEqual(closed.params["origin_state"], "ENTERING")
            self.assertEqual(closed.params["target_state"], "CONTROLLED_CLOSE")

            stored = load_instance_state(td, opened.params["instance_id"])
            self.assertIsNotNone(stored)
            self.assertEqual(stored.state, "CONTROLLED_CLOSE")