import tempfile
import unittest
from unittest import mock

from real.strategy_allocator import CapitalReservation, reserve_capital
from real.strategy_ownership import build_strategy_ownership
from real.strategy_runtime import StrategyInstanceState, StrategyRecoveryView
from real.strategy_state_store import save_instance_state
from scripts.build_snapshot import (
    _build_portfolio_ownership_summary_status,
    _build_real_orphan_positions_status,
    _build_real_strategy_ambiguous_ownership_status,
    _build_real_strategy_manual_assets_status,
    _build_real_strategy_operator_mode_status,
    _build_real_strategy_operator_summary_status,
    _build_real_strategy_triple_status,
)


class TestBuildSnapshotRealStrategyUiCompletionV1040(unittest.TestCase):
    def test_builds_triple_and_portfolio_visibility_surfaces(self):
        with tempfile.TemporaryDirectory() as td:
            save_instance_state(
                td,
                StrategyInstanceState(
                    instance_id="inst-1",
                    strategy_id="rocket_2_anchors",
                    state="ACTIVE",
                    symbols={
                        "rocket": "ETHUSDT",
                        "anchor_a": "BTCUSDT",
                        "anchor_b": "BNBUSDT",
                    },
                    owned_assets=["ETH", "BTC", "BNB"],
                    target_weights={"rocket": 0.2, "anchor_a": 0.4, "anchor_b": 0.4},
                    allocated_qty={"rocket": 0.25, "anchor_a": 0.5, "anchor_b": 0.5},
                    recovery=StrategyRecoveryView(
                        reconcile_status="OK",
                        safe_to_resume=True,
                        owned_confidence=1.0,
                        external_mutation_detected=False,
                        recommended_action="NONE",
                        details={},
                    ),
                    ownership=build_strategy_ownership(
                        strategy_id="rocket_2_anchors",
                        instance_id="inst-1",
                    ),
                    last_updated_utc="2026-03-28T22:00:00Z",
                ),
            )

            ok, _ = reserve_capital(
                runtime_root=td,
                reservation=CapitalReservation(
                    strategy_id="rocket_2_anchors",
                    instance_id="inst-1",
                    amount_quote=25.0,
                    reserve_reason="ENTRY",
                    ts_utc="2026-03-28T22:00:00Z",
                ),
                equity_quote=100.0,
            )
            self.assertTrue(ok)

            real_portfolio = {
                "status": "OK",
                "portfolio_total_usd_display": 100.0,
                "balances": [
                    {"asset": "BNB", "free": "1.0", "locked": "0", "usd_value": 300.0},
                    {"asset": "ETH", "free": "0.25", "locked": "0", "usd_value": 500.0},
                    {"asset": "BTC", "free": "0.5", "locked": "0", "usd_value": 25000.0},
                    {"asset": "XRP", "free": "12", "locked": "0", "usd_value": 7.2},
                    {"asset": "DOGE", "free": "3", "locked": "0", "usd_value": 0.6},
                ],
            }

            triple = _build_real_strategy_triple_status(td)
            manual = _build_real_strategy_manual_assets_status(td, real_portfolio)
            orphan = _build_real_orphan_positions_status(td, real_portfolio)
            ambiguous = _build_real_strategy_ambiguous_ownership_status(td, real_portfolio)
            summary = _build_portfolio_ownership_summary_status(td, real_portfolio)
            operator_summary = _build_real_strategy_operator_summary_status(td)

            self.assertEqual(triple["status"], "OK")
            self.assertEqual(triple["items_count"], 1)
            self.assertEqual(triple["items"][0]["rocket_symbol"], "ETHUSDT")
            self.assertEqual(triple["items"][0]["take_profit_orders_count"], 0)

            self.assertEqual(manual["status"], "ATTENTION")
            self.assertEqual(manual["items_count"], 1)
            self.assertEqual(manual["items"][0]["asset"], "XRP")

            self.assertEqual(orphan["status"], "ATTENTION")
            self.assertEqual(orphan["items_count"], 1)
            self.assertEqual(orphan["items"][0]["asset"], "XRP")

            self.assertEqual(ambiguous["status"], "EMPTY")
            self.assertEqual(ambiguous["items_count"], 0)

            self.assertEqual(summary["status"], "ATTENTION")
            self.assertEqual(summary["reserved_capital_usd"], 25.0)
            self.assertEqual(summary["free_capital_usd"], 75.0)
            self.assertEqual(summary["manual_assets_count"], 1)
            self.assertEqual(summary["dust_assets_count"], 1)
            self.assertEqual(summary["service_assets_count"], 1)

            self.assertEqual(operator_summary["status"], "ATTENTION")
            self.assertTrue(operator_summary["strategy_requires_attention"])
            self.assertTrue(operator_summary["included_in_operator_attention"])
            self.assertEqual(operator_summary["attention_source_scope"], "STRATEGY")

    def test_operator_mode_surface_reflects_manage_only_env(self):
        with mock.patch.dict("os.environ", {"MB_REAL_MANAGE_ONLY": "1", "MB_REAL_AUTOTRADE_ENABLED": "0"}, clear=False):
            surf = _build_real_strategy_operator_mode_status()
        self.assertEqual(surf["status"], "MANAGE_ONLY")
        self.assertTrue(surf["manage_only_enabled"])
        self.assertFalse(surf["new_entries_allowed"])