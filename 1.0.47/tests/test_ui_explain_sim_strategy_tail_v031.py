import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.explain_panel import render_explain_panel


class TestUiExplainSimStrategyTailV031(unittest.TestCase):
    def test_explain_renders_sim_strategy_section(self):
        snap = CoreSnapshot(
            ts_utc="2026-02-15T00:00:00+00:00",
            status={
                "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
                "policy_trace_tail": [],
                "policy_reason_registry": {"version": 1, "codes": {}},
                "sim_strategy_tail": [
                    {
                        "ts_utc": "2026-02-15T00:00:00+00:00",
                        "reason_code": "SIM_STRATEGY_PROPOSED",
                        "payload": {"strategy_id": "noop", "symbol": "BTCUSDT", "action": "SIM_OPEN"},
                    }
                ],
            },
        )
        out = render_explain_panel(snap, max_tail_items=10)
        self.assertIn("SIM Strategy Sandbox", out)
        self.assertIn("noop", out)
