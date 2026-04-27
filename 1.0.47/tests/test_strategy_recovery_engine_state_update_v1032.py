import tempfile
import unittest

from real.strategy_exchange_snapshot import StrategyExchangeSnapshot
from real.strategy_recovery_engine import reconcile_and_persist_instance, reconcile_instance
from real.strategy_runtime import StrategyInstanceState, StrategyRecoveryView
from real.strategy_state_store import load_instance_state, save_instance_state
from scripts.build_snapshot import _build_real_strategy_recovery_status


class TestStrategyRecoveryEngineStateUpdateV1032(unittest.TestCase):
    def test_reconcile_and_persist_updates_recovery_block_and_snapshot_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = StrategyInstanceState(
                instance_id="inst-1",
                strategy_id="rocket_2_anchors",
                state="ACTIVE",
                symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT", "anchor_b": "BNBUSDT"},
                owned_assets=["ETH", "BTC", "BNB"],
                recovery=StrategyRecoveryView(
                    reconcile_status="PENDING",
                    safe_to_resume=False,
                    owned_confidence=0.0,
                    external_mutation_detected=False,
                    recommended_action="RUN_RECONCILE_BEFORE_RESUME",
                    details={"source": "seed"},
                ),
                last_updated_utc="2026-03-28T10:00:00Z",
            )
            save_instance_state(tmp, state)

            snapshot = StrategyExchangeSnapshot(
                fetched_at_utc="2026-03-28T10:05:00Z",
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

            updated = reconcile_and_persist_instance(
                runtime_root=tmp,
                state=state,
                exchange_snapshot=snapshot,
            )

            self.assertIsNotNone(updated.recovery)
            self.assertEqual(updated.recovery.reconcile_status, "OK")
            self.assertTrue(updated.recovery.safe_to_resume)
            self.assertEqual(updated.last_updated_utc, "2026-03-28T10:05:00Z")

            loaded = load_instance_state(tmp, "inst-1")
            self.assertIsNotNone(loaded)
            self.assertIsNotNone(loaded.recovery)
            self.assertEqual(loaded.recovery.reconcile_status, "OK")
            self.assertTrue(loaded.recovery.safe_to_resume)
            self.assertEqual(loaded.recovery.details["present_assets"], ["BNB", "BTC", "ETH"])
            self.assertEqual(loaded.recovery.details["snapshot_freshness_status"], "FRESH")
            self.assertFalse(loaded.recovery.details["offline_protective_fill_detected"])

            surface = _build_real_strategy_recovery_status(tmp)
            self.assertEqual(surface["status"], "OK")
            self.assertEqual(surface["items_count"], 1)
            self.assertEqual(surface["items"][0]["reconcile_status"], "OK")
            self.assertTrue(surface["items"][0]["safe_to_resume"])
            self.assertEqual(surface["items"][0]["snapshot_freshness_status"], "FRESH")
            self.assertEqual(surface["items"][0]["protective_status"], "NOT_REQUIRED")
            self.assertFalse(surface["items"][0]["offline_protective_fill_detected"])

    def test_reconcile_diverged_when_owned_orders_exist_without_expected_assets(self):
        state = StrategyInstanceState(
            instance_id="inst-2",
            strategy_id="rocket_2_anchors",
            state="ENTERING",
            symbols={"rocket": "ETHUSDT"},
            owned_assets=["ETH"],
        )

        snapshot = StrategyExchangeSnapshot(
            fetched_at_utc="2026-03-28T10:05:00Z",
            balances=[],
            open_orders_by_symbol={
                "ETHUSDT": [
                    {
                        "symbol": "ETHUSDT",
                        "clientOrderId": "mb:rocket_2_anchors:inst-2:rocket:ENTRY:1",
                        "status": "NEW",
                    }
                ]
            },
            all_orders_by_symbol={},
            trades_by_symbol={},
        )

        result = reconcile_instance(state=state, exchange_snapshot=snapshot)

        self.assertEqual(result["reconcile_status"], "DIVERGED")
        self.assertFalse(result["safe_to_resume"])
        self.assertEqual(result["recommended_action"], "REVIEW_ORDER_OWNERSHIP")
        self.assertEqual(result["owned_orders_count"], 1)