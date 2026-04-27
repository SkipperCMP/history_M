import tempfile
import unittest

from real.strategy_runtime import StrategyInstanceState, StrategyOwnershipView
from real.strategy_state_store import save_instance_state
from scripts.build_snapshot import _build_real_strategy_instances_status, _build_real_strategy_ownership_status


class TestBuildSnapshotRealStrategyOwnershipSurfaceV1034(unittest.TestCase):
    def test_builds_real_strategy_ownership_surface_from_state_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            save_instance_state(
                tmp,
                StrategyInstanceState(
                    instance_id="inst-1",
                    strategy_id="rocket_2_anchors",
                    state="ACTIVE",
                    symbols={"rocket": "ETHUSDT"},
                    ownership=StrategyOwnershipView(
                        owner_type="STRATEGY",
                        owner_strategy_id="rocket_2_anchors",
                        owner_instance_id="inst-1",
                        ownership_status="OWNED",
                        takeover_required=False,
                        details={"source": "strategy_instance_seed"},
                    ),
                    last_updated_utc="2026-03-28T12:00:00Z",
                ),
            )

            inst = _build_real_strategy_instances_status(tmp)
            own = _build_real_strategy_ownership_status(tmp)

            self.assertEqual(inst["status"], "OK")
            self.assertEqual(inst["items"][0]["owner_type"], "STRATEGY")
            self.assertEqual(inst["items"][0]["ownership_status"], "OWNED")
            self.assertFalse(inst["items"][0]["takeover_required"])

            self.assertEqual(own["status"], "OK")
            self.assertEqual(own["items_count"], 1)
            self.assertEqual(own["items"][0]["owner_type"], "STRATEGY")
            self.assertEqual(own["items"][0]["owner_instance_id"], "inst-1")
            self.assertFalse(own["items"][0]["takeover_required"])