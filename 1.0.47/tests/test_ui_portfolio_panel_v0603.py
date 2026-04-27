import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard
from ui.widgets.portfolio_panel import render_portfolio_panel


class TestUiPortfolioPanelV0603(unittest.TestCase):
    def test_live_dashboard_includes_portfolio_section(self):
        snap = CoreSnapshot(
            ts_utc="2026-02-27T00:00:00+00:00",
            status={
                "now_utc": "2026-02-27T00:00:00+00:00",
                "status_payload_version": "v1",
                "real_portfolio": {
                    "status": "OK",
                    "fee_asset": "BNB",
                    "source": "binance_spot",
                    "portfolio_total_usd_raw": 19.625,
                    "portfolio_total_usd_display": 19.63,
                    "fetched_at_utc": "2026-02-27T00:00:02+00:00",
                    "fetch_latency_ms": 87,
                    "reason": None,
                    "error": None,
                    "balances": [
                        {"asset": "USDT", "free": "10", "locked": "0", "usd_value": 10.0},
                        {"asset": "BNB", "free": "0.1", "locked": "0", "usd_value": 3.21},
                        {"asset": "BTC", "free": "0.0001", "locked": "0", "usd_value": 4.0},
                        {"asset": "XRP", "free": "4", "locked": "0", "usd_value": 1.5},
                        {"asset": "SOL", "free": "0.02", "locked": "0", "usd_value": 0.92},
                    ],
                },
            },
            schema_version=1,
        )

        out = render_live_dashboard(snap)
        self.assertIn("### Portfolio", out)
        self.assertIn("fee_asset: BNB", out)
        self.assertIn("portfolio_total_usd_raw: 19.625", out)
        self.assertIn("portfolio_total_usd_display: 19.63", out)
        self.assertIn(
            "balance_summary: $19.63 | USDT 10 | BTC 0.0001 ($4.00) | BNB 0.1 ($3.21) | +2 ASSETS ($2.42)",
            out,
        )
        self.assertIn("fetched_at_utc: 2026-02-27T00:00:02+00:00", out)
        self.assertIn("fetch_latency_ms: 87", out)
        self.assertIn("BNB: free=0.1 locked=0 usd_value=$3.21", out)
        self.assertIn("BTC: free=0.0001 locked=0 usd_value=$4.00", out)

    def test_portfolio_panel_balance_summary_hides_zero_btc_and_keeps_usdt_bnb(self):
        snap = CoreSnapshot(
            ts_utc="2026-02-27T00:00:00+00:00",
            status={
                "real_portfolio": {
                    "status": "OK",
                    "portfolio_total_usd_display": 24.81,
                    "balances": [
                        {"asset": "USDT", "free": "24.61", "locked": "0", "usd_value": 24.61},
                        {"asset": "BNB", "free": "0.00003", "locked": "0", "usd_value": 0.20},
                        {"asset": "BTC", "free": "0", "locked": "0", "usd_value": 0.0},
                    ],
                },
            },
            schema_version=1,
        )

        out = render_portfolio_panel(snap)
        self.assertIn("balance_summary: $24.81 | USDT 24.61 | BNB 0.00003 ($0.20)", out)
        self.assertNotIn("BTC 0", out)