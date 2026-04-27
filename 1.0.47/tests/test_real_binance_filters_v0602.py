import os
import unittest

from real.adapters.binance_spot import BinanceSpotAdapter, BinanceSpotConfig


class _FakeTransport:
    def __init__(self):
        self.calls = []

    def request(self, method: str, url: str, *, headers, body):
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "body": body})
        return 200, {"content-type": "application/json"}, b'{"ok": true}'


class TestRealBinanceFiltersV0602(unittest.TestCase):
    def setUp(self):
        self._old = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old)

    def _arm_env(self):
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"
        # Keep default MB_REAL_VALIDATE_FILTERS=1 (do not disable)

    def _exchange_info(self):
        return {
            "symbols": [
                {
                    "symbol": "BTCUSDT",
                    "filters": [
                        {"filterType": "LOT_SIZE", "minQty": "0.001", "stepSize": "0.001"},
                        {"filterType": "MIN_NOTIONAL", "minNotional": "10"},
                    ],
                }
            ]
        }

    def test_place_order_denied_without_rules_when_validation_enabled(self):
        self._arm_env()
        tr = _FakeTransport()
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="s", base_url="https://api.test"),
            transport=tr,
            now_ms=lambda: 1000,
        )

        with self.assertRaises(RuntimeError):
            ad.place_order({"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quoteOrderQty": "10"})

        self.assertEqual(tr.calls, [])

    def test_min_notional_rejects_small_quote_order_qty(self):
        self._arm_env()
        tr = _FakeTransport()
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="s", base_url="https://api.test"),
            transport=tr,
            now_ms=lambda: 1000,
            exchange_info=self._exchange_info(),
        )

        with self.assertRaises(RuntimeError):
            ad.place_order({"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quoteOrderQty": "9.99"})

        self.assertEqual(tr.calls, [])

    def test_lot_size_rejects_step_misalignment(self):
        self._arm_env()
        tr = _FakeTransport()
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="s", base_url="https://api.test"),
            transport=tr,
            now_ms=lambda: 1000,
            exchange_info=self._exchange_info(),
        )

        with self.assertRaises(RuntimeError):
            ad.place_order({"symbol": "BTCUSDT", "side": "SELL", "type": "MARKET", "quantity": "0.0015"})

        self.assertEqual(tr.calls, [])

    def test_accepts_valid_quote_order_qty_and_sends_request(self):
        self._arm_env()
        tr = _FakeTransport()
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="s", base_url="https://api.test"),
            transport=tr,
            now_ms=lambda: 1000,
            exchange_info=self._exchange_info(),
        )

        res = ad.place_order({"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quoteOrderQty": "10"})
        self.assertTrue(res.get("ok"))
        self.assertEqual(len(tr.calls), 1)