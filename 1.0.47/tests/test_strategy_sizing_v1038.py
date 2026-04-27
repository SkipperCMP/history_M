import unittest
from decimal import Decimal

from real.strategy_sizing import (
    REJECTION_LEG_MIN_NOTIONAL_FAILED,
    StrategySymbolFilters,
    plan_weighted_entry,
)


class TestStrategySizingV1038(unittest.TestCase):
    def test_plan_weighted_entry_ready(self):
        plan = plan_weighted_entry(
            total_quote=100.0,
            reserve_quote=10.0,
            target_weights={"rocket": 0.2, "anchor_a": 0.4, "anchor_b": 0.4},
            symbol_by_leg={
                "rocket": "ETHUSDT",
                "anchor_a": "BTCUSDT",
                "anchor_b": "BNBUSDT",
            },
            price_by_symbol={
                "ETHUSDT": 2000.0,
                "BTCUSDT": 50000.0,
                "BNBUSDT": 300.0,
            },
            filters_by_symbol={
                "ETHUSDT": StrategySymbolFilters("ETHUSDT", Decimal("0.001"), Decimal("0.001"), Decimal("0.01"), Decimal("5")),
                "BTCUSDT": StrategySymbolFilters("BTCUSDT", Decimal("0.00001"), Decimal("0.00001"), Decimal("0.01"), Decimal("5")),
                "BNBUSDT": StrategySymbolFilters("BNBUSDT", Decimal("0.001"), Decimal("0.001"), Decimal("0.01"), Decimal("5")),
            },
        )

        self.assertEqual(plan.status, "READY")
        self.assertEqual(plan.reason_code, "OK")
        self.assertEqual(len(plan.legs), 3)

    def test_plan_weighted_entry_rejects_min_notional(self):
        plan = plan_weighted_entry(
            total_quote=13.0,
            reserve_quote=0.0,
            target_weights={"rocket": 0.2, "anchor_a": 0.4, "anchor_b": 0.4},
            symbol_by_leg={
                "rocket": "ETHUSDT",
                "anchor_a": "BTCUSDT",
                "anchor_b": "BNBUSDT",
            },
            price_by_symbol={
                "ETHUSDT": 2000.0,
                "BTCUSDT": 50000.0,
                "BNBUSDT": 300.0,
            },
            filters_by_symbol={
                "ETHUSDT": StrategySymbolFilters("ETHUSDT", Decimal("0.001"), Decimal("0.001"), Decimal("0.01"), Decimal("5")),
                "BTCUSDT": StrategySymbolFilters("BTCUSDT", Decimal("0.00001"), Decimal("0.00001"), Decimal("0.01"), Decimal("5")),
                "BNBUSDT": StrategySymbolFilters("BNBUSDT", Decimal("0.001"), Decimal("0.001"), Decimal("0.01"), Decimal("5")),
            },
        )

        self.assertEqual(plan.status, "REJECTED")
        self.assertEqual(plan.reason_code, REJECTION_LEG_MIN_NOTIONAL_FAILED)