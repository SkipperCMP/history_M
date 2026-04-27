import unittest
from decimal import Decimal

from real.fee_asset_topup import build_fee_topup_plan


class TestFeeAssetTopupV0604(unittest.TestCase):
    def test_skips_when_enough_fee_asset(self):
        plan = build_fee_topup_plan(
            balances=[{"asset": "BNB", "free": "0.10", "locked": "0"}],
            fee_asset="BNB",
            quote_asset="USDT",
            min_free=Decimal("0.02"),
            target_free=Decimal("0.05"),
            price=Decimal("300"),
            buffer_pct=Decimal("0.05"),
            min_notional=Decimal("10"),
        )
        self.assertEqual(plan.status, "SKIPPED")
        self.assertEqual(plan.reason, "ENOUGH_FEE_ASSET")

    def test_plans_topup_when_below_min_free(self):
        plan = build_fee_topup_plan(
            balances=[{"asset": "BNB", "free": "0.00", "locked": "0"}],
            fee_asset="BNB",
            quote_asset="USDT",
            min_free=Decimal("0.02"),
            target_free=Decimal("0.05"),
            price=Decimal("200"),
            buffer_pct=Decimal("0.05"),
            min_notional=Decimal("10"),
        )
        self.assertEqual(plan.status, "OK")
        self.assertIsNotNone(plan.order_payload)
        self.assertEqual(plan.order_payload["symbol"], "BNBUSDT")
        self.assertEqual(plan.order_payload["type"], "MARKET")
        self.assertEqual(plan.order_payload["side"], "BUY")
        self.assertIn("quoteOrderQty", plan.order_payload)

    def test_min_notional_floor_applies(self):
        plan = build_fee_topup_plan(
            balances=[{"asset": "BNB", "free": "0.019", "locked": "0"}],
            fee_asset="BNB",
            quote_asset="USDT",
            min_free=Decimal("0.02"),
            target_free=Decimal("0.02"),
            price=Decimal("200"),
            buffer_pct=Decimal("0.00"),
            min_notional=Decimal("10"),
        )
        self.assertEqual(plan.status, "OK")
        self.assertEqual(plan.quote_order_qty, "10")