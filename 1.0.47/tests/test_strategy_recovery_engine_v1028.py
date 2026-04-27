import unittest

from real.strategy_exchange_snapshot import StrategyExchangeSnapshot
from real.strategy_recovery_engine import reconcile_instance
from real.strategy_runtime import StrategyInstanceState, StrategyProtectiveOrderLink


class TestStrategyRecoveryEngineV1028(unittest.TestCase):
    def test_reconcile_ok_when_expected_assets_and_owned_orders_are_present(self):
        state = StrategyInstanceState(
            instance_id="inst-1",
            strategy_id="rocket_2_anchors",
            state="ACTIVE",
            symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT", "anchor_b": "BNBUSDT"},
            owned_assets=["ETH", "BTC", "BNB"],
        )

        snapshot = StrategyExchangeSnapshot(
            fetched_at_utc="2026-03-27T12:00:00Z",
            balances=[
                {"asset": "ETH", "free": "0.5", "locked": "0"},
                {"asset": "BTC", "free": "0.1", "locked": "0"},
                {"asset": "BNB", "free": "1.0", "locked": "0"},
            ],
            open_orders_by_symbol={
                "ETHUSDT": [
                    {
                        "symbol": "ETHUSDT",
                        "clientOrderId": "mb:rocket_2_anchors:inst-1:rocket:ENTRY:1",
                        "status": "NEW",
                    }
                ]
            },
            all_orders_by_symbol={},
            trades_by_symbol={},
        )

        result = reconcile_instance(state=state, exchange_snapshot=snapshot)

        self.assertEqual(result["reconcile_status"], "OK")
        self.assertTrue(result["safe_to_resume"])
        self.assertEqual(result["owned_confidence"], 1.0)
        self.assertFalse(result["external_mutation_detected"])

    def test_reconcile_partial_when_only_part_of_assets_is_present(self):
        state = StrategyInstanceState(
            instance_id="inst-2",
            strategy_id="rocket_2_anchors",
            state="ACTIVE",
            symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT", "anchor_b": "BNBUSDT"},
            owned_assets=["ETH", "BTC", "BNB"],
        )

        snapshot = StrategyExchangeSnapshot(
            fetched_at_utc="2026-03-27T12:00:00Z",
            balances=[
                {"asset": "ETH", "free": "0.5", "locked": "0"},
            ],
            open_orders_by_symbol={},
            all_orders_by_symbol={},
            trades_by_symbol={},
        )

        result = reconcile_instance(state=state, exchange_snapshot=snapshot)

        self.assertEqual(result["reconcile_status"], "PARTIAL")
        self.assertFalse(result["safe_to_resume"])
        self.assertEqual(result["recommended_action"], "REVIEW_AND_RESTORE")
        self.assertEqual(result["owned_confidence"], round(1.0 / 3.0, 4))

    def test_reconcile_marks_protective_missing_when_position_exists_without_active_protection(self):
        state = StrategyInstanceState(
            instance_id="inst-3",
            strategy_id="rocket_2_anchors",
            state="ACTIVE",
            symbols={"rocket": "ETHUSDT"},
            owned_assets=["ETH"],
            protective_orders=[
                StrategyProtectiveOrderLink(
                    parent_leg_id="rocket",
                    symbol="ETHUSDT",
                    protective_role="STOP",
                    client_order_id="mb:rocket_2_anchors:inst-3:rocket:STOP:1",
                    status="PLANNED",
                    parent_client_order_id="mb:rocket_2_anchors:inst-3:rocket:ENTRY:1",
                ),
                StrategyProtectiveOrderLink(
                    parent_leg_id="rocket",
                    symbol="ETHUSDT",
                    protective_role="TP",
                    client_order_id="mb:rocket_2_anchors:inst-3:rocket:TP:1",
                    status="PLANNED",
                    parent_client_order_id="mb:rocket_2_anchors:inst-3:rocket:ENTRY:1",
                ),
            ],
        )

        snapshot = StrategyExchangeSnapshot(
            fetched_at_utc="2026-03-28T13:05:00Z",
            balances=[
                {"asset": "ETH", "free": "0.5", "locked": "0"},
            ],
            open_orders_by_symbol={},
            all_orders_by_symbol={},
            trades_by_symbol={},
        )

        result = reconcile_instance(state=state, exchange_snapshot=snapshot)

        self.assertEqual(result["reconcile_status"], "PROTECTIVE_MISSING")
        self.assertFalse(result["safe_to_resume"])
        self.assertEqual(result["recommended_action"], "RESTORE_PROTECTION")
        self.assertEqual(result["protective_status"], "MISSING")
        self.assertEqual(result["protective_orders_count"], 2)
        self.assertEqual(result["open_protective_orders_count"], 0)

    def test_reconcile_marks_snapshot_stale_as_reconcile_data_too_old(self):
        state = StrategyInstanceState(
            instance_id="inst-stale",
            strategy_id="rocket_2_anchors",
            state="ACTIVE",
            symbols={"rocket": "ETHUSDT"},
            owned_assets=["ETH"],
            last_updated_utc="2026-03-28T10:00:00Z",
        )

        snapshot = StrategyExchangeSnapshot(
            fetched_at_utc="2000-01-01T00:00:00Z",
            balances=[{"asset": "ETH", "free": "0.5", "locked": "0"}],
            open_orders_by_symbol={},
            all_orders_by_symbol={},
            trades_by_symbol={},
        )

        result = reconcile_instance(state=state, exchange_snapshot=snapshot)

        self.assertEqual(result["reconcile_status"], "RECONCILE_DATA_TOO_OLD")
        self.assertFalse(result["safe_to_resume"])
        self.assertEqual(result["recommended_action"], "WAIT_FOR_FRESH_EXCHANGE_SNAPSHOT")
        self.assertEqual(result["snapshot_freshness_status"], "STALE")

    def test_reconcile_marks_entry_timeout_when_entering_state_is_old_without_assets(self):
        state = StrategyInstanceState(
            instance_id="inst-timeout",
            strategy_id="rocket_2_anchors",
            state="ENTERING",
            symbols={"rocket": "ETHUSDT"},
            owned_assets=["ETH"],
            last_updated_utc="2026-03-28T10:00:00Z",
        )

        snapshot = StrategyExchangeSnapshot(
            fetched_at_utc="2026-03-28T10:10:30Z",
            balances=[],
            open_orders_by_symbol={},
            all_orders_by_symbol={},
            trades_by_symbol={},
        )

        result = reconcile_instance(state=state, exchange_snapshot=snapshot)

        self.assertEqual(result["reconcile_status"], "ENTRY_TIMEOUT")
        self.assertFalse(result["safe_to_resume"])
        self.assertEqual(result["recommended_action"], "REVIEW_ENTRY_TIMEOUT")
        self.assertEqual(result["state_age_sec"], 630.0)

    def test_reconcile_detects_offline_protective_trigger(self):
        state = StrategyInstanceState(
            instance_id="inst-offline-protective",
            strategy_id="rocket_2_anchors",
            state="ACTIVE",
            symbols={"rocket": "ETHUSDT"},
            owned_assets=["ETH"],
            protective_orders=[
                StrategyProtectiveOrderLink(
                    parent_leg_id="rocket",
                    symbol="ETHUSDT",
                    protective_role="STOP",
                    client_order_id="mb:rocket_2_anchors:inst-offline-protective:rocket:STOP:1",
                    status="PLANNED",
                    parent_client_order_id="mb:rocket_2_anchors:inst-offline-protective:rocket:ENTRY:1",
                ),
                StrategyProtectiveOrderLink(
                    parent_leg_id="rocket",
                    symbol="ETHUSDT",
                    protective_role="TP",
                    client_order_id="mb:rocket_2_anchors:inst-offline-protective:rocket:TP:1",
                    status="PLANNED",
                    parent_client_order_id="mb:rocket_2_anchors:inst-offline-protective:rocket:ENTRY:1",
                ),
            ],
            last_updated_utc="2026-03-28T10:00:00Z",
        )

        snapshot = StrategyExchangeSnapshot(
            fetched_at_utc="2026-03-28T10:05:00Z",
            balances=[],
            open_orders_by_symbol={},
            all_orders_by_symbol={
                "ETHUSDT": [
                    {
                        "symbol": "ETHUSDT",
                        "clientOrderId": "mb:rocket_2_anchors:inst-offline-protective:rocket:STOP:1",
                        "status": "FILLED",
                    }
                ]
            },
            trades_by_symbol={
                "ETHUSDT": [
                    {
                        "symbol": "ETHUSDT",
                        "clientOrderId": "mb:rocket_2_anchors:inst-offline-protective:rocket:STOP:1",
                        "qty": "0.5",
                    }
                ]
            },
        )

        result = reconcile_instance(state=state, exchange_snapshot=snapshot)

        self.assertEqual(result["reconcile_status"], "PROTECTIVE_TRIGGERED_OFFLINE")
        self.assertFalse(result["safe_to_resume"])
        self.assertEqual(result["protective_status"], "TRIGGERED_OFFLINE")
        self.assertTrue(result["offline_protective_fill_detected"])
        self.assertEqual(
            result["triggered_protective_order_ids"],
            ["mb:rocket_2_anchors:inst-offline-protective:rocket:STOP:1"],
        )
        self.assertEqual(result["recommended_action"], "REVIEW_PROTECTIVE_OUTCOME")