import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.explain_panel import render_explain_panel


class TestUiExplainStrategyStatsDistributionV034(unittest.TestCase):
    def test_explain_renders_action_symbol_distributions(self):
        snap = CoreSnapshot(
            ts_utc="2026-02-16T00:00:00+00:00",
            status={
                "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
                "policy_trace_tail": [],
                "policy_reason_registry": {"version": 1, "codes": {}},
                "sim_strategy_stats": {
                    "total": 3,
                    "by_strategy": {"heartbeat": 3},
                    "by_action": {"SIM_CLOSE": 1, "SIM_OPEN": 2},
                    "by_symbol": {"BTCUSDT": 3},
                },
                "sim_strategy_tail": [],
            },
        )
        out = render_explain_panel(snap, strategy_id="heartbeat", max_tail_items=10)
        self.assertIn("by_action:", out)
        self.assertIn("SIM_OPEN:2", out)
        self.assertIn("SIM_CLOSE:1", out)
        self.assertIn("by_symbol:", out)
        self.assertIn("BTCUSDT:3", out)
