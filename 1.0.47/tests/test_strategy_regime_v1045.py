import unittest

from real.strategy_features import StrategyFeatureSet
from real.strategy_regime import assess_strategy_regime


class TestStrategyRegimeV1045(unittest.TestCase):
    def test_assess_strategy_regime_detects_trend_up(self):
        regime = assess_strategy_regime(
            StrategyFeatureSet(
                market_status="READY",
                market_symbol="BTCUSDT",
                market_timeframe="1m",
                market_trend="UP",
                points_count=5,
                latest_price=105.0,
                latest_close=105.0,
                price_return_pct=0.05,
                price_range_pct=0.05,
                strategy_intelligence_status="OK",
                top_strategy_id="rocket_2_anchors",
                top_strategy_score=120.0,
                strategies_count=1,
                active_instances_count=0,
                monitoring_status="READY",
                safe_mode_status="NORMAL",
                real_operator_mode="AUTOTRADE",
            )
        )

        self.assertEqual(regime.regime, "TREND_UP")
        self.assertEqual(regime.reason_code, "TREND_UP_CONFIRMED")
        self.assertGreater(regime.confidence, 0.45)

    def test_assess_strategy_regime_blocks_when_safe_mode_is_degraded(self):
        regime = assess_strategy_regime(
            StrategyFeatureSet(
                market_status="READY",
                market_symbol="BTCUSDT",
                market_timeframe="1m",
                market_trend="UP",
                points_count=5,
                latest_price=105.0,
                latest_close=105.0,
                price_return_pct=0.05,
                price_range_pct=0.05,
                strategy_intelligence_status="OK",
                top_strategy_id="rocket_2_anchors",
                top_strategy_score=120.0,
                strategies_count=1,
                active_instances_count=0,
                monitoring_status="READY",
                safe_mode_status="DEGRADED",
                real_operator_mode="AUTOTRADE",
            )
        )

        self.assertEqual(regime.regime, "UNSAFE")
        self.assertEqual(regime.reason_code, "SAFE_MODE_DEGRADED")
        self.assertEqual(regime.confidence, 0.0)