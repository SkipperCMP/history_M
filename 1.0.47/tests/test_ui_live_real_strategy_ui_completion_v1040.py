import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveRealStrategyUiCompletionV1040(unittest.TestCase):
    def test_dashboard_includes_strategy_completion_panels(self):
        status = {
            "real_strategy_operator_mode": {
                "version": 1,
                "status": "MANAGE_ONLY",
                "manage_only_enabled": True,
                "autotrade_enabled": False,
                "new_entries_allowed": False,
                "allowed_actions": ["RECONCILE", "REVIEW"],
                "summary": "MANAGE_ONLY enabled.",
            },
            "real_strategy_operator_summary": {
                "version": 1,
                "status": "ATTENTION",
                "instances_count": 1,
                "attention_count": 1,
                "safe_to_resume_count": 0,
                "protection_alerts_count": 0,
                "recovery_alerts_count": 1,
                "strategy_requires_attention": True,
                "included_in_operator_attention": True,
                "attention_source_scope": "STRATEGY",
                "summary": "REAL strategy attention required.",
                "recommended_operator_action": "RUN_RECONCILE_BEFORE_RESUME",
            },
            "real_strategy_triple": {
                "version": 1,
                "status": "OK",
                "items_count": 1,
                "summary": "REAL strategy triple visibility ready.",
                "items": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "instance_id": "inst-1",
                        "state": "ACTIVE",
                        "rocket_symbol": "ETHUSDT",
                        "anchor_a_symbol": "BTCUSDT",
                        "anchor_b_symbol": "BNBUSDT",
                        "stop_orders_count": 3,
                        "take_profit_orders_count": 3,
                        "safe_to_resume": True,
                    }
                ],
            },
            "real_orphan_positions": {
                "version": 1,
                "status": "ATTENTION",
                "items_count": 1,
                "summary": "REAL orphan positions detected: 1.",
                "items": [
                    {
                        "asset": "XRP",
                        "free": "12",
                        "locked": "0",
                        "usd_value": 7.2,
                        "possible_reason": "UNCLAIMED_BALANCE",
                    }
                ],
            },
            "real_strategy_manual_assets": {
                "version": 1,
                "status": "ATTENTION",
                "items_count": 1,
                "summary": "REAL manual/unclaimed assets detected: 1.",
                "items": [
                    {
                        "asset": "XRP",
                        "free": "12",
                        "locked": "0",
                        "usd_value": 7.2,
                        "classification": "MANUAL_OR_UNCLAIMED",
                    }
                ],
            },
            "real_strategy_ambiguous_ownership": {
                "version": 1,
                "status": "ATTENTION",
                "items_count": 1,
                "summary": "REAL ambiguous ownership items detected: 1.",
                "items": [
                    {
                        "asset": "ETH",
                        "usd_value": 500.0,
                        "claimed_by": [
                            {"strategy_id": "rocket_2_anchors", "instance_id": "inst-1"},
                            {"strategy_id": "rocket_2_anchors", "instance_id": "inst-2"},
                        ],
                    }
                ],
            },
            "portfolio_ownership_summary": {
                "version": 1,
                "status": "ATTENTION",
                "total_equity_usd": 100.0,
                "free_capital_usd": 75.0,
                "reserved_capital_usd": 25.0,
                "strategy_owned_assets_count": 3,
                "manual_assets_count": 1,
                "orphan_assets_count": 1,
                "ambiguous_assets_count": 1,
                "service_assets_count": 1,
                "dust_assets_count": 1,
                "manage_only_enabled": True,
                "autotrade_enabled": False,
                "summary": "Portfolio ownership attention required.",
                "capital_by_strategy": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "reserved_capital_usd": 25.0,
                        "instances_count": 1,
                    }
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-28T22:00:00Z", status=status))

        self.assertIn("### REAL Strategy Operator Mode", out)
        self.assertIn("=== MontrixBot :: REAL Strategy Operator Mode (read-only) ===", out)
        self.assertIn("manage_only_enabled:         True", out)

        self.assertIn("### REAL Strategy Triple", out)
        self.assertIn("rocket_symbol=ETHUSDT", out)
        self.assertIn("take_profit_orders_count=3", out)

        self.assertIn("### REAL Orphan Positions", out)
        self.assertIn("possible_reason=UNCLAIMED_BALANCE", out)

        self.assertIn("### REAL Strategy Manual Assets", out)
        self.assertIn("classification=MANUAL_OR_UNCLAIMED", out)

        self.assertIn("### REAL Strategy Ambiguous Ownership", out)
        self.assertIn("claimed_by=rocket_2_anchors:inst-1,rocket_2_anchors:inst-2", out)

        self.assertIn("### Portfolio Ownership Summary", out)
        self.assertIn("reserved_capital_usd:        25.0", out)
        self.assertIn("strategy_id=rocket_2_anchors reserved_capital_usd=25.0", out)

        self.assertIn("included_in_operator_attention: True", out)
        self.assertIn("attention_source_scope:      STRATEGY", out)