import tempfile
import unittest

from real.strategy_runtime import StrategyInstanceState, StrategyOwnershipView
from real.strategy_state_store import load_instance_state, save_instance_state


class TestStrategyStateStoreOwnershipViewV1034(unittest.TestCase):
    def test_ownership_view_roundtrips_through_state_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = StrategyInstanceState(
                instance_id="inst-own",
                strategy_id="rocket_2_anchors",
                state="ACTIVE",
                symbols={"rocket": "ETHUSDT"},
                ownership=StrategyOwnershipView(
                    owner_type="STRATEGY",
                    owner_strategy_id="rocket_2_anchors",
                    owner_instance_id="inst-own",
                    ownership_status="OWNED",
                    takeover_required=False,
                    details={"source": "seed"},
                ),
                last_updated_utc="2026-03-28T12:00:00Z",
            )

            save_instance_state(tmp, state)
            loaded = load_instance_state(tmp, "inst-own")

            self.assertIsNotNone(loaded)
            self.assertIsNotNone(loaded.ownership)
            self.assertEqual(loaded.ownership.owner_type, "STRATEGY")
            self.assertEqual(loaded.ownership.owner_strategy_id, "rocket_2_anchors")
            self.assertEqual(loaded.ownership.owner_instance_id, "inst-own")
            self.assertEqual(loaded.ownership.ownership_status, "OWNED")
            self.assertFalse(loaded.ownership.takeover_required)