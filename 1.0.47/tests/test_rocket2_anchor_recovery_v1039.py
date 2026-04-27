import tempfile
import unittest

from real.strategy_runtime import StrategyInstanceState
from real.strategy_state_store import save_instance_state
from real.strategies.rocket2_anchor_recovery import (
    derive_rocket2_instance_id,
    find_existing_rocket2_instance,
    seed_rocket2_recovery_view,
)


class TestRocket2AnchorRecoveryV1039(unittest.TestCase):
    def test_derive_instance_id_is_stable_for_same_seed(self):
        a = derive_rocket2_instance_id(
            ts_utc="2026-03-28T22:00:00Z",
            params={"portfolio_id": "main"},
            symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT"},
        )
        b = derive_rocket2_instance_id(
            ts_utc="2026-03-28T22:00:00Z",
            params={"portfolio_id": "main"},
            symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT"},
        )

        self.assertEqual(a, b)
        self.assertTrue(a.startswith("r2a_"))

    def test_find_existing_instance_matches_by_symbols(self):
        with tempfile.TemporaryDirectory() as td:
            save_instance_state(
                td,
                StrategyInstanceState(
                    instance_id="inst-1",
                    strategy_id="rocket_2_anchors",
                    state="ENTERING",
                    symbols={
                        "rocket": "ETHUSDT",
                        "anchor_a": "BTCUSDT",
                        "anchor_b": "BNBUSDT",
                    },
                    last_updated_utc="2026-03-28T22:00:00Z",
                ),
            )

            item = find_existing_rocket2_instance(
                runtime_root=td,
                instance_id_hint="",
                symbols={
                    "rocket": "ETHUSDT",
                    "anchor_a": "BTCUSDT",
                    "anchor_b": "BNBUSDT",
                },
            )

            self.assertIsNotNone(item)
            self.assertEqual(item.instance_id, "inst-1")

    def test_seed_recovery_view_is_pending_and_fail_closed(self):
        view = seed_rocket2_recovery_view()
        self.assertEqual(view.reconcile_status, "PENDING")
        self.assertFalse(view.safe_to_resume)
        self.assertEqual(view.recommended_action, "RUN_RECONCILE_BEFORE_RESUME")