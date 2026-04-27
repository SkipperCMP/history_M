import json
import os
import unittest

from real.adapters.binance_spot import BinanceSpotAdapter, BinanceSpotConfig


class _FakeTransport:
    def request(self, method, url, headers=None, body=None):
        if "/api/v3/account" in url:
            payload = {
                "balances": [
                    {"asset": "USDT", "free": "10.0", "locked": "0.0"},
                    {"asset": "BNB", "free": "1.5", "locked": "0.0"},
                ]
            }
            return 200, {}, json.dumps(payload).encode("utf-8")

        if "/api/v3/openOrders" in url:
            payload = [{"symbol": "ETHUSDT", "clientOrderId": "mb:rocket_2_anchors:inst-1:rocket:ENTRY:1"}]
            return 200, {}, json.dumps(payload).encode("utf-8")

        if "/api/v3/order" in url:
            payload = {"symbol": "ETHUSDT", "clientOrderId": "mb:rocket_2_anchors:inst-1:rocket:ENTRY:1", "status": "FILLED"}
            return 200, {}, json.dumps(payload).encode("utf-8")

        if "/api/v3/allOrders" in url:
            payload = [{"symbol": "ETHUSDT", "status": "FILLED"}]
            return 200, {}, json.dumps(payload).encode("utf-8")

        if "/api/v3/myTrades" in url:
            payload = [{"symbol": "ETHUSDT", "qty": "0.5"}]
            return 200, {}, json.dumps(payload).encode("utf-8")

        if "/api/v3/exchangeInfo" in url:
            payload = {"symbols": []}
            return 200, {}, json.dumps(payload).encode("utf-8")

        raise AssertionError(f"unexpected url: {url}")


class TestBinanceSpotRecoveryApiV1028(unittest.TestCase):
    def setUp(self):
        self._old = dict(os.environ)
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old)

    def test_recovery_methods_return_expected_shapes(self):
        adapter = BinanceSpotAdapter(
            BinanceSpotConfig(
                api_key="k",
                api_secret="s",
                base_url="https://example.test",
                timeout_sec=1.0,
            ),
            transport=_FakeTransport(),
        )

        open_orders = adapter.get_open_orders(symbol="ETHUSDT")
        self.assertEqual(len(open_orders), 1)
        self.assertEqual(open_orders[0]["symbol"], "ETHUSDT")

        order = adapter.get_order(symbol="ETHUSDT", client_order_id="mb:rocket_2_anchors:inst-1:rocket:ENTRY:1")
        self.assertEqual(order["status"], "FILLED")

        all_orders = adapter.get_all_orders(symbol="ETHUSDT")
        self.assertEqual(len(all_orders), 1)

        trades = adapter.get_my_trades(symbol="ETHUSDT")
        self.assertEqual(len(trades), 1)

        bnb = adapter.get_asset_balance("BNB")
        self.assertEqual(bnb["asset"], "BNB")
        self.assertEqual(bnb["free"], "1.5")