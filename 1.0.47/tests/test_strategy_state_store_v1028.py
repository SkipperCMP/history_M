import tempfile
import unittest

from real.strategy_runtime import StrategyInstanceState, StrategyOrderLink, StrategyProtectiveOrderLink
from real.strategy_state_store import (
    delete_instance_state,
    list_instance_ids,
    load_instance_state,
    save_instance_state,
)


class TestStrategyStateStoreV1028(unittest.TestCase):
    def test_save_load_and_delete_instance_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = StrategyInstanceState(
                instance_id="inst-1",
                strategy_id="rocket_2_anchors",
                state="ENTERING",
                symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT", "anchor_b": "BNBUSDT"},
                owned_assets=["ETH", "BTC", "BNB"],
                target_weights={"rocket": 0.2, "anchor_a": 0.4, "anchor_b": 0.4},
                allocated_qty={"rocket": 0.5},
                owned_orders=[
                    StrategyOrderLink(
                        order_id="1001",
                        client_order_id="mb:rocket_2_anchors:inst-1:rocket:ENTRY:1",
                        symbol="ETHUSDT",
                        leg_id="rocket",
                        order_role="ENTRY",
                        status="NEW",
                        qty=0.5,
                    )
                ],
                last_updated_utc="2026-03-27T12:00:00Z",
            )

            save_instance_state(tmp, state)

            self.assertEqual(list_instance_ids(tmp), ["inst-1"])

            loaded = load_instance_state(tmp, "inst-1")
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.instance_id, "inst-1")
            self.assertEqual(loaded.strategy_id, "rocket_2_anchors")
            self.assertEqual(loaded.symbols["rocket"], "ETHUSDT")
            self.assertEqual(len(loaded.owned_orders), 1)
            self.assertEqual(loaded.owned_orders[0].client_order_id, "mb:rocket_2_anchors:inst-1:rocket:ENTRY:1")

            delete_instance_state(tmp, "inst-1")
            self.assertEqual(list_instance_ids(tmp), [])
            self.assertIsNone(load_instance_state(tmp, "inst-1"))


    def test_save_load_instance_state_with_protective_orders(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = StrategyInstanceState(
                instance_id="inst-prot",
                strategy_id="rocket_2_anchors",
                state="ACTIVE",
                symbols={"rocket": "ETHUSDT"},
                protective_orders=[
                    StrategyProtectiveOrderLink(
                        parent_leg_id="rocket",
                        symbol="ETHUSDT",
                        protective_role="STOP",
                        client_order_id="mb:rocket_2_anchors:inst-prot:rocket:STOP:1",
                        status="PLANNED",
                        parent_client_order_id="mb:rocket_2_anchors:inst-prot:rocket:ENTRY:1",
                    ),
                    StrategyProtectiveOrderLink(
                        parent_leg_id="rocket",
                        symbol="ETHUSDT",
                        protective_role="TP",
                        client_order_id="mb:rocket_2_anchors:inst-prot:rocket:TP:1",
                        status="PLANNED",
                        parent_client_order_id="mb:rocket_2_anchors:inst-prot:rocket:ENTRY:1",
                    ),
                ],
                last_updated_utc="2026-03-28T13:00:00Z",
            )

            save_instance_state(tmp, state)
            loaded = load_instance_state(tmp, "inst-prot")

            self.assertIsNotNone(loaded)
            self.assertEqual(len(loaded.protective_orders), 2)
            self.assertEqual(loaded.protective_orders[0].protective_role, "STOP")
            self.assertEqual(loaded.protective_orders[1].protective_role, "TP")
            self.assertEqual(
                loaded.protective_orders[0].parent_client_order_id,
                "mb:rocket_2_anchors:inst-prot:rocket:ENTRY:1",
            )