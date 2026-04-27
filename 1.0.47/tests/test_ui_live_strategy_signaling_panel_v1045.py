import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import (
    render_live_dashboard,
    render_strategy_signaling_panel,
)


class TestUiLiveStrategySignalingPanelV1045(unittest.TestCase):
    def test_strategy_signaling_panel_is_rendered(self):
        snap = CoreSnapshot(
            ts_utc="2026-03-29T12:00:00Z",
            status={
                "strategy_signaling": {
                    "version": 1,
                    "status": "READY",
                    "signal_generation_mode": "DETERMINISTIC_FOUNDATION_V1",
                    "feature_snapshot": {
                        "top_strategy_id": "rocket_2_anchors",
                        "top_strategy_score": 120.0,
                        "market_trend": "UP",
                        "price_return_pct": 0.05,
                        "price_range_pct": 0.05,
                    },
                    "regime": {
                        "regime": "TREND_UP",
                        "confidence": 0.9,
                        "reason_code": "TREND_UP_CONFIRMED",
                    },
                    "signals": [
                        {
                            "strategy_id": "rocket_2_anchors",
                            "signal_bias": "LONG_BIAS",
                            "signal_confidence": 0.9,
                            "signal_strength": 0.9,
                            "recommended_action": "PRIORITIZE_REVIEW",
                            "reason_code": "TREND_UP_SIGNAL",
                        }
                    ],
                    "top_signal": {
                        "strategy_id": "rocket_2_anchors",
                        "signal_bias": "LONG_BIAS",
                        "signal_confidence": 0.9,
                        "signal_strength": 0.9,
                        "recommended_action": "PRIORITIZE_REVIEW",
                        "selection_decision": "ALLOW",
                    },
                    "primary_reason_code": "TREND_UP_SIGNAL",
                    "recommended_operator_action": "Review the top-ranked strategy under the current regime before enabling execution.",
                    "summary": "regime=TREND_UP top_strategy=rocket_2_anchors bias=LONG_BIAS",
                    "sources_checked": ["market_chart_surface", "strategy_intelligence"],
                }
            },
        )

        panel = render_strategy_signaling_panel(snap)
        self.assertIn("=== MontrixBot :: Strategy Signaling (read-only) ===", panel)
        self.assertIn("status:                      READY", panel)
        self.assertIn("signal_generation_mode:      DETERMINISTIC_FOUNDATION_V1", panel)
        self.assertIn("regime:                      TREND_UP", panel)
        self.assertIn("top_signal:", panel)
        self.assertIn("signals:", panel)
        self.assertIn("recommended_action=PRIORITIZE_REVIEW", panel)

        dashboard = render_live_dashboard(snap)
        self.assertIn("### Strategy Signaling", dashboard)
        self.assertIn("=== MontrixBot :: Strategy Signaling (read-only) ===", dashboard)