import os
import unittest

from real.adapters.binance_spot import BinanceSpotAdapter, BinanceSpotConfig


class _FakeTransport:
    def __init__(self, *, status: int = 200, payload: dict | None = None):
        self.calls = []
        self._status = status
        self._payload = payload or {}

    def request(self, method: str, url: str, *, headers, body):
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "body": body})
        import json

        return self._status, {"content-type": "application/json"}, json.dumps(self._payload).encode("utf-8")


class TestRealBinanceSpotAdapterV0601(unittest.TestCase):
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

    def test_denies_network_by_default(self):
        tr = _FakeTransport(payload={"ok": True})
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="s", base_url="https://example.invalid"),
            transport=tr,
            now_ms=lambda: 1700000000000,
        )

        with self.assertRaises(RuntimeError):
            ad.get_exchange_info()

        self.assertEqual(tr.calls, [])

    def test_builds_exchange_info_request_when_armed(self):
        self._arm_env()
        tr = _FakeTransport(payload={"timezone": "UTC"})
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="s", base_url="https://api.test"),
            transport=tr,
            now_ms=lambda: 1700000000000,
        )

        res = ad.get_exchange_info()
        self.assertEqual(res.get("timezone"), "UTC")
        self.assertEqual(len(tr.calls), 1)
        call = tr.calls[0]
        self.assertEqual(call["method"], "GET")
        self.assertEqual(call["url"], "https://api.test/api/v3/exchangeInfo")
        self.assertEqual(call["headers"].get("X-MBX-APIKEY"), "k")
        self.assertIsNone(call["body"])

    def test_signed_account_request_includes_timestamp_and_signature(self):
        self._arm_env()
        tr = _FakeTransport(payload={"balances": [{"asset": "USDT", "free": "1", "locked": "0"}]})
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="secret", base_url="https://api.test"),
            transport=tr,
            now_ms=lambda: 123,
        )

        balances = ad.get_balances()
        self.assertEqual(balances[0]["asset"], "USDT")

        call = tr.calls[0]
        self.assertEqual(call["method"], "GET")
        # URL must include timestamp and signature
        self.assertIn("/api/v3/account?", call["url"])
        self.assertIn("timestamp=123", call["url"])
        self.assertIn("signature=", call["url"])

    def test_place_order_posts_form_body_when_armed(self):
        self._arm_env()
        tr = _FakeTransport(payload={"orderId": 1})
        ad = BinanceSpotAdapter(
            BinanceSpotConfig(api_key="k", api_secret="secret", base_url="https://api.test"),
            transport=tr,
            now_ms=lambda: 1000,
        )

        # Provide minimal exchangeInfo rules for validation
        ad.set_exchange_info(
            {
                "symbols": [
                    {
                        "symbol": "BTCUSDT",
                        "filters": [
                            {"filterType": "LOT_SIZE", "minQty": "0.0001", "stepSize": "0.0001"},
                            {"filterType": "MIN_NOTIONAL", "minNotional": "10"},
                        ],
                    }
                ]
            }
        )

        res = ad.place_order({"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quoteOrderQty": "10"})
        self.assertEqual(res.get("orderId"), 1)

        call = tr.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["url"], "https://api.test/api/v3/order")
        self.assertIsInstance(call["body"], (bytes, bytearray))
        self.assertIn(b"symbol=BTCUSDT", call["body"])
        self.assertIn(b"timestamp=1000", call["body"])
        self.assertIn(b"signature=", call["body"])