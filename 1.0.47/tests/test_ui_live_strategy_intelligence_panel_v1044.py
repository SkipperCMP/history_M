import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import (
    render_live_dashboard,
    render_strategy_intelligence_panel,
)


class TestUiLiveStrategyIntelligencePanelV1044(unittest.TestCase):
    def test_strategy_intelligence_panel_is_rendered_in_dashboard(self):
        snap = CoreSnapshot(
            ts_utc="2026-03-29T12:00:00Z",
            status={
                "strategy_intelligence": {
                    "version": 1,
                    "status": "OK",
                    "outcomes_count": 3,
                    "strategies_count": 2,
                    "max_active_strategies": 1,
                    "summary": "Strategy intelligence ready.",
                    "top_strategies": [
                        {
                            "rank": 1,
                            "strategy_id": "rocket_2_anchors",
                            "score": 101.5,
                            "outcomes_count": 2,
                            "win_rate": 0.5,
                            "avg_pnl": 3.0,
                            "max_drawdown": 4.0,
                            "risk_adjusted_return": 1.2,
                        }
                    ],
                    "scores": {
                        "rocket_2_anchors": {
                            "score": 101.5,
                            "outcomes_count": 2,
                            "win_rate": 0.5,
                            "avg_pnl": 3.0,
                            "max_drawdown": 4.0,
                        },
                        "mean_revert": {
                            "score": 88.0,
                            "outcomes_count": 1,
                            "win_rate": 1.0,
                            "avg_pnl": 1.0,
                            "max_drawdown": 0.0,
                        },
                    },
                    "selection_decisions": [
                        {
                            "strategy_id": "rocket_2_anchors",
                            "decision": "ALLOW",
                            "reason_code": "TOP_RANKED_CAPACITY_AVAILABLE",
                            "rank": 1,
                            "score": 101.5,
                        }
                    ],
                }
            },
        )

        panel = render_strategy_intelligence_panel(snap)
        self.assertIn("=== MontrixBot :: Strategy Intelligence (read-only) ===", panel)
        self.assertIn("status:                      OK", panel)
        self.assertIn("top_strategies:", panel)
        self.assertIn("strategy_id=rocket_2_anchors", panel)
        self.assertIn("selection_decisions:", panel)
        self.assertIn("decision=ALLOW", panel)

        dashboard = render_live_dashboard(snap)
        self.assertIn("### Strategy Intelligence", dashboard)
        self.assertIn("=== MontrixBot :: Strategy Intelligence (read-only) ===", dashboard)