import unittest

from real.strategy_ranking import RankedStrategy
from real.strategy_runtime import StrategyInstanceState
from real.strategy_selection import select_strategies


class TestStrategySelectionV1043(unittest.TestCase):
    def test_selection_blocks_already_active_and_limits_new_entries(self):
        ranked = [
            RankedStrategy(
                rank=1,
                strategy_id="rocket_2_anchors",
                score=101.0,
                outcomes_count=5,
                win_rate=0.8,
                avg_pnl=4.0,
                max_drawdown=1.0,
                risk_adjusted_return=2.0,
            ),
            RankedStrategy(
                rank=2,
                strategy_id="mean_revert",
                score=99.0,
                outcomes_count=5,
                win_rate=0.7,
                avg_pnl=3.0,
                max_drawdown=1.5,
                risk_adjusted_return=1.8,
            ),
        ]
        active_instances = [
            StrategyInstanceState(
                instance_id="inst-1",
                strategy_id="rocket_2_anchors",
                state="ACTIVE",
                symbols={"rocket": "ETHUSDT"},
            )
        ]

        decisions = select_strategies(
            ranked,
            active_instances=active_instances,
            max_active_strategies=1,
            top_n=2,
        )

        self.assertEqual(decisions[0].decision, "BLOCK")
        self.assertEqual(decisions[0].reason_code, "ALREADY_ACTIVE")
        self.assertEqual(decisions[1].decision, "BLOCK")
        self.assertEqual(decisions[1].reason_code, "ACTIVE_LIMIT_REACHED")