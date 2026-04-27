import tempfile
import unittest

from real.strategy_runtime import StrategyInstanceState, StrategyRecoveryView
from real.strategy_state_store import load_instance_state, save_instance_state


class TestStrategyStateStoreRecoveryViewV1031(unittest.TestCase):
    def test_recovery_view_roundtrips_through_state_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = StrategyInstanceState(
                instance_id="inst-r",
                strategy_id="rocket_2_anchors",
                state="ENTERING",
                symbols={"rocket": "ETHUSDT"},
                recovery=StrategyRecoveryView(
                    reconcile_status="PENDING",
                    safe_to_resume=False,
                    owned_confidence=0.25,
                    external_mutation_detected=False,
                    recommended_action="RUN_RECONCILE_BEFORE_RESUME",
                    details={"source": "seed"},
                ),
                last_updated_utc="2026-03-28T10:00:00Z",
            )

            save_instance_state(tmp, state)
            loaded = load_instance_state(tmp, "inst-r")

            self.assertIsNotNone(loaded)
            self.assertIsNotNone(loaded.recovery)
            self.assertEqual(loaded.recovery.reconcile_status, "PENDING")
            self.assertFalse(loaded.recovery.safe_to_resume)
            self.assertEqual(loaded.recovery.owned_confidence, 0.25)
            self.assertEqual(loaded.recovery.recommended_action, "RUN_RECONCILE_BEFORE_RESUME")