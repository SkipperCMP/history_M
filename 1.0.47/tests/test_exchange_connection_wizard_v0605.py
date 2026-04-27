import io
import os
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch

from real.exchange_connection_wizard import build_connection_wizard_report
from scripts import exchange_connection_wizard_cli as wizard_cli


class TestExchangeConnectionWizardV0605(unittest.TestCase):
    def setUp(self):
        self._old = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old)

    def test_blocked_in_safe_mode(self):
        os.environ["MB_REAL_SAFE_MODE"] = "1"
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"
        r = build_connection_wizard_report(do_ping=False, ping_fn=lambda: {"ok": True})
        self.assertEqual(r.status, "BLOCKED")
        self.assertEqual(r.reason, "SAFE_MODE_OBSERVABILITY_ONLY")

    def test_warn_missing_keys_when_armed_and_mode_ok(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ.pop("MB_BINANCE_API_KEY", None)
        os.environ.pop("MB_BINANCE_API_SECRET", None)
        r = build_connection_wizard_report(do_ping=True, ping_fn=lambda: {"ok": True})
        self.assertEqual(r.status, "WARN")
        self.assertEqual(r.reason, "MISSING_API_KEYS")

    def test_ok_ready_no_ping(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ["MB_BINANCE_API_KEY"] = "k"
        os.environ["MB_BINANCE_API_SECRET"] = "s"
        r = build_connection_wizard_report(do_ping=False, ping_fn=lambda: {"ok": True})
        self.assertEqual(r.status, "OK")
        self.assertEqual(r.reason, "READY_NO_PING")
        self.assertIsNone(r.balances)

    def test_ok_ping(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ["MB_BINANCE_API_KEY"] = "k"
        os.environ["MB_BINANCE_API_SECRET"] = "s"
        r = build_connection_wizard_report(do_ping=True, ping_fn=lambda: {"pong": True})
        self.assertEqual(r.status, "OK")
        self.assertEqual(r.reason, "PING_OK")
        self.assertEqual(r.ping, {"pong": True})

    def test_ok_balances_selected_assets(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ["MB_BINANCE_API_KEY"] = "k"
        os.environ["MB_BINANCE_API_SECRET"] = "s"
        r = build_connection_wizard_report(
            do_ping=False,
            do_balances=True,
            balances_fn=lambda: [
                {"asset": "USDT", "free": "12.5", "locked": "0.5"},
                {"asset": "BNB", "free": "1.25", "locked": "0"},
                {"asset": "BTC", "free": "0.01", "locked": "0.002"},
                {"asset": "ETH", "free": "9", "locked": "0"},
            ],
            balance_assets=["USDT", "BNB", "BTC"],
        )
        self.assertEqual(r.status, "OK")
        self.assertEqual(
            r.balances,
            [
                {"asset": "USDT", "free": "12.5", "locked": "0.5", "total": "13.0"},
                {"asset": "BNB", "free": "1.25", "locked": "0", "total": "1.25"},
                {"asset": "BTC", "free": "0.01", "locked": "0.002", "total": "0.012"},
            ],
        )

    def test_cli_prints_balance_block(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ["MB_BINANCE_API_KEY"] = "k"
        os.environ["MB_BINANCE_API_SECRET"] = "s"

        class _Adapter:
            def __init__(self, *args, **kwargs):
                pass

            def get_balances(self):
                return [
                    {"asset": "USDT", "free": "12.5", "locked": "0.5"},
                    {"asset": "BNB", "free": "1.25", "locked": "0"},
                    {"asset": "BTC", "free": "0.01", "locked": "0.002"},
                ]

            def ping(self):
                return {"ok": True}

        buf = io.StringIO()
        with patch.object(wizard_cli, "BinanceSpotAdapter", _Adapter):
            with patch("sys.argv", ["exchange_connection_wizard", "--balances"]):
                with redirect_stdout(buf):
                    rc = wizard_cli.main()

        out = buf.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn('"balances": [', out)
        self.assertIn("=== ACCOUNT BALANCE ===", out)
        self.assertIn("USDT: 13.0", out)
        self.assertIn("BNB : 1.25", out)
        self.assertIn("BTC : 0.012", out)


    def test_cli_loads_local_dotenv_file(self):
        os.environ.pop("MB_REAL_SAFE_MODE", None)
        os.environ.pop("MB_PANIC_STOP", None)
        os.environ.pop("MB_REAL_MODE", None)
        os.environ.pop("MB_REAL_ARMED", None)
        os.environ.pop("MB_BINANCE_API_KEY", None)
        os.environ.pop("MB_BINANCE_API_SECRET", None)

        class _Adapter:
            def __init__(self, *args, **kwargs):
                pass

            def get_balances(self):
                return [
                    {"asset": "USDT", "free": "1234", "locked": "0"},
                    {"asset": "BNB", "free": "1.2", "locked": "0"},
                    {"asset": "BTC", "free": "0.01", "locked": "0"},
                ]

            def ping(self):
                return {"ok": True}

        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            old_cwd = os.getcwd()
            try:
                Path(td, ".env").write_text(
                    "MB_REAL_SAFE_MODE=0\n"
                    "MB_PANIC_STOP=0\n"
                    "MB_REAL_MODE=binance_spot\n"
                    "MB_REAL_ARMED=1\n"
                    "MB_BINANCE_API_KEY=dotenv_key\n"
                    "MB_BINANCE_API_SECRET=dotenv_secret\n",
                    encoding="utf-8",
                )
                os.chdir(td)
                with patch.object(wizard_cli, "BinanceSpotAdapter", _Adapter):
                    with patch("sys.argv", ["exchange_connection_wizard", "--balances"]):
                        with redirect_stdout(buf):
                            rc = wizard_cli.main()
            finally:
                os.chdir(old_cwd)

        out = buf.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn("USDT: 1234", out)
        self.assertIn("BNB : 1.2", out)
        self.assertIn("BTC : 0.01", out)
        
        
if __name__ == "__main__":
    unittest.main()