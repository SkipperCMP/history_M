import unittest

from real.strategy_ranking import rank_strategies
from real.strategy_scoring import StrategyScore


class TestStrategyRankingV1043(unittest.TestCase):
    def test_rank_strategies_is_deterministic_on_ties(self):
        ranked = rank_strategies(
            [
                StrategyScore(
                    strategy_id="zeta",
                    outcomes_count=2,
                    wins_count=1,
                    losses_count=1,
                    win_rate=0.5,
                    avg_pnl=1.0,
                    total_pnl=2.0,
                    max_drawdown=1.0,
                    risk_adjusted_return=1.0,
                    score=50.0,
                ),
                StrategyScore(
                    strategy_id="alpha",
                    outcomes_count=2,
                    wins_count=1,
                    losses_count=1,
                    win_rate=0.5,
                    avg_pnl=1.0,
                    total_pnl=2.0,
                    max_drawdown=1.0,
                    risk_adjusted_return=1.0,
                    score=50.0,
                ),
            ]
        )
        self.assertEqual([x.strategy_id for x in ranked], ["alpha", "zeta"])
        self.assertEqual([x.rank for x in ranked], [1, 2])