import unittest

from real.strategy_features import extract_strategy_features


class TestStrategyFeaturesV1045(unittest.TestCase):
    def test_extract_strategy_features_from_snapshot_surfaces(self):
        features = extract_strategy_features(
            {
                "market_chart_surface": {
                    "status": "READY",
                    "symbol": "BTCUSDT",
                    "timeframe": "1m",
                    "trend": "UP",
                    "points_count": 3,
                    "latest_price": 105.0,
                    "latest_close": 105.0,
                    "points": [
                        {"close": 100.0},
                        {"close": 102.0},
                        {"close": 105.0},
                    ],
                },
                "strategy_intelligence": {
                    "status": "OK",
                    "strategies_count": 2,
                    "top_strategies": [
                        {"strategy_id": "rocket_2_anchors", "score": 120.0},
                    ],
                },
                "real_strategy_instances": {
                    "instances_count": 1,
                },
                "monitoring_state": {"status": "READY"},
                "safe_mode_status": "NORMAL",
                "real_strategy_operator_mode": {"status": "AUTOTRADE"},
            }
        )

        self.assertEqual(features.market_status, "READY")
        self.assertEqual(features.market_symbol, "BTCUSDT")
        self.assertEqual(features.market_timeframe, "1m")
        self.assertEqual(features.market_trend, "UP")
        self.assertEqual(features.points_count, 3)
        self.assertEqual(features.top_strategy_id, "rocket_2_anchors")
        self.assertEqual(features.top_strategy_score, 120.0)
        self.assertEqual(features.active_instances_count, 1)
        self.assertEqual(features.monitoring_status, "READY")
        self.assertEqual(features.safe_mode_status, "NORMAL")
        self.assertEqual(features.real_operator_mode, "AUTOTRADE")
        self.assertAlmostEqual(features.price_return_pct, 0.05)
        self.assertAlmostEqual(features.price_range_pct, 0.05)