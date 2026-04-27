import tempfile
import unittest

from real.strategy_outcomes import build_outcome_record, save_outcome_record
from scripts.build_snapshot import _build_strategy_intelligence_status


class TestBuildSnapshotStrategyIntelligenceV1043(unittest.TestCase):
    def test_strategy_intelligence_surface_contains_scores_ranking_and_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            save_outcome_record(
                tmp,
                build_outcome_record(
                    instance_id="inst-1",
                    strategy_id="rocket_2_anchors",
                    pnl_quote=5.0,
                    duration_sec=100.0,
                    exit_reason="TAKE_PROFIT",
                    closed_at_utc="2026-03-29T10:00:00Z",
                ),
            )
            save_outcome_record(
                tmp,
                build_outcome_record(
                    instance_id="inst-2",
                    strategy_id="mean_revert",
                    pnl_quote=1.0,
                    duration_sec=200.0,
                    exit_reason="TAKE_PROFIT",
                    closed_at_utc="2026-03-29T10:05:00Z",
                ),
            )

            status = _build_strategy_intelligence_status(tmp)

            self.assertEqual(status["version"], 1)
            self.assertEqual(status["status"], "OK")
            self.assertEqual(status["outcomes_count"], 2)
            self.assertEqual(status["strategies_count"], 2)
            self.assertIn("rocket_2_anchors", status["scores"])
            self.assertEqual(status["top_strategies"][0]["rank"], 1)
            self.assertTrue(status["selection_decisions"])