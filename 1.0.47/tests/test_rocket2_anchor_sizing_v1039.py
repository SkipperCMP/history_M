import unittest

from real.strategies.rocket2_anchor_sizing import (
    default_rocket2_target_weights,
    normalize_rocket2_symbols,
    owned_assets_from_rocket2_symbols,
)


class TestRocket2AnchorSizingV1039(unittest.TestCase):
    def test_normalize_symbols_supports_nested_and_legacy_inputs(self):
        symbols = normalize_rocket2_symbols(
            {
                "symbols": {
                    "rocket": "ethusdt",
                    "anchor_a": "btcusdt",
                },
                "anchor_b_symbol": "bnbusdt",
            }
        )

        self.assertEqual(
            symbols,
            {
                "rocket": "ETHUSDT",
                "anchor_a": "BTCUSDT",
                "anchor_b": "BNBUSDT",
            },
        )

    def test_owned_assets_are_derived_from_symbols(self):
        assets = owned_assets_from_rocket2_symbols(
            {
                "rocket": "ETHUSDT",
                "anchor_a": "BTCUSDT",
                "anchor_b": "BNBUSDT",
            }
        )
        self.assertEqual(assets, ["BNB", "BTC", "ETH"])

    def test_default_target_weights_are_filtered_by_present_symbols(self):
        weights = default_rocket2_target_weights(
            {
                "rocket": "ETHUSDT",
                "anchor_a": "BTCUSDT",
            }
        )
        self.assertEqual(weights, {"rocket": 0.2, "anchor_a": 0.4})