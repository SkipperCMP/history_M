import tempfile
import unittest

from real.strategy_outcomes import build_outcome_record, save_outcome_record
from real.strategy_scoring import score_all_strategies


class TestStrategyScoringV1043(unittest.TestCase):
    def test_score_all_strategies_aggregates_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            save_outcome_record(
                tmp,
                build_outcome_record(
                    instance_id="a1",
                    strategy_id="rocket_2_anchors",
                    pnl_quote=10.0,
                    duration_sec=300.0,
                    exit_reason="TAKE_PROFIT",
                    closed_at_utc="2026-03-29T10:00:00Z",
                ),
            )
            save_outcome_record(
                tmp,
                build_outcome_record(
                    instance_id="a2",
                    strategy_id="rocket_2_anchors",
                    pnl_quote=-4.0,
                    duration_sec=200.0,
                    exit_reason="STOP_LOSS",
                    closed_at_utc="2026-03-29T11:00:00Z",
                ),
            )
            save_outcome_record(
                tmp,
                build_outcome_record(
                    instance_id="b1",
                    strategy_id="mean_revert",
                    pnl_quote=3.0,
                    duration_sec=180.0,
                    exit_reason="TAKE_PROFIT",
                    closed_at_utc="2026-03-29T12:00:00Z",
                ),
            )

            scores = score_all_strategies(__import__("real.strategy_outcomes", fromlist=["list_outcome_records"]).list_outcome_records(tmp))
            rocket = scores["rocket_2_anchors"]

            self.assertEqual(rocket.outcomes_count, 2)
            self.assertEqual(rocket.wins_count, 1)
            self.assertEqual(rocket.losses_count, 1)
            self.assertAlmostEqual(rocket.win_rate, 0.5)
            self.assertAlmostEqual(rocket.total_pnl, 6.0)
            self.assertAlmostEqual(rocket.avg_pnl, 3.0)
            self.assertGreaterEqual(rocket.max_drawdown, 4.0)
            self.assertGreater(rocket.score, 0.0)
            self.assertIn("mean_revert", scores)