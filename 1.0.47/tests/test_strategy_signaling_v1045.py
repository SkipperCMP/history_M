import unittest

from real.strategy_signaling import build_strategy_signaling_surface


class TestStrategySignalingV1045(unittest.TestCase):
    def test_build_strategy_signaling_surface_produces_top_signal(self):
        surface = build_strategy_signaling_surface(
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
                        {"rank": 1, "strategy_id": "rocket_2_anchors", "score": 120.0},
                        {"rank": 2, "strategy_id": "mean_revert", "score": 90.0},
                    ],
                    "selection_decisions": [
                        {
                            "strategy_id": "rocket_2_anchors",
                            "decision": "ALLOW",
                            "reason_code": "TOP_RANKED_CAPACITY_AVAILABLE",
                            "rank": 1,
                            "score": 120.0,
                        },
                        {
                            "strategy_id": "mean_revert",
                            "decision": "BLOCK",
                            "reason_code": "ACTIVE_LIMIT_REACHED",
                            "rank": 2,
                            "score": 90.0,
                        },
                    ],
                },
                "real_strategy_instances": {"instances_count": 0},
                "monitoring_state": {"status": "READY"},
                "safe_mode_status": "NORMAL",
                "real_strategy_operator_mode": {"status": "AUTOTRADE"},
            }
        )

        self.assertEqual(surface["version"], 1)
        self.assertEqual(surface["status"], "READY")
        self.assertEqual(surface["signal_generation_mode"], "DETERMINISTIC_FOUNDATION_V1")
        self.assertEqual(surface["regime"]["regime"], "TREND_UP")
        self.assertEqual(surface["feature_snapshot"]["top_strategy_id"], "rocket_2_anchors")
        self.assertTrue(surface["signals"])
        self.assertEqual(surface["top_signal"]["strategy_id"], "rocket_2_anchors")
        self.assertEqual(surface["top_signal"]["signal_bias"], "LONG_BIAS")
        self.assertEqual(surface["top_signal"]["recommended_action"], "PRIORITIZE_REVIEW")
        self.assertEqual(surface["signals"][1]["recommended_action"], "HOLD")