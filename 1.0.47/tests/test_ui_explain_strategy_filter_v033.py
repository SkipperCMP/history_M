import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.explain_panel import render_explain_panel


class TestUiExplainStrategyFilterV033(unittest.TestCase):
    def test_filters_sim_strategy_tail_by_selected_strategy(self):
        snap = CoreSnapshot(
            ts_utc="2026-02-16T00:00:00+00:00",
            status={
                "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
                "policy_trace_tail": [],
                "policy_reason_registry": {"version": 1, "codes": {}},
                "sim_strategy_stats": {"total": 3, "by_strategy": {"heartbeat": 2, "noop": 1}},
                "sim_strategy_tail": [
                    {
                        "ts_utc": "2026-02-16T00:00:01+00:00",
                        "reason_code": "SIM_STRATEGY_PROPOSED",
                        "payload": {"strategy_id": "noop", "symbol": "BTCUSDT", "action": "SIM_OPEN"},
                    },
                    {
                        "ts_utc": "2026-02-16T00:00:02+00:00",
                        "reason_code": "SIM_STRATEGY_PROPOSED",
                        "payload": {"strategy_id": "heartbeat", "symbol": "BTCUSDT", "action": "SIM_OPEN"},
                    },
                    {
                        "ts_utc": "2026-02-16T00:00:03+00:00",
                        "reason_code": "SIM_STRATEGY_PROPOSED",
                        "payload": {"strategy_id": "heartbeat", "symbol": "BTCUSDT", "action": "SIM_OPEN"},
                    },
                ],
            },
        )

        out = render_explain_panel(snap, strategy_id="heartbeat", max_tail_items=10)
        self.assertIn("selected_strategy: heartbeat", out)
        self.assertIn("proposals_session_selected: 2", out)
        self.assertIn("tail_items_selected_total: 2", out)
        # Ensure noop line is not present in filtered output lines
        self.assertNotIn(" noop ", out)
