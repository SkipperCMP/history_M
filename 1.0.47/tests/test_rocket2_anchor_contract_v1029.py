import unittest

from real.strategies.rocket2_anchor_contract import (
    ROCKET2_STATE_ACTIVE,
    ROCKET2_STATE_CONTROLLED_CLOSE,
    ROCKET2_STATE_ENTERING,
    ROCKET2_STATE_IDLE,
    ROCKET2_STATE_RESTORE_PENDING,
    can_transition,
    infer_target_state,
    require_transition,
)


class TestRocket2AnchorContractV1029(unittest.TestCase):
    def test_allowed_transitions(self):
        self.assertTrue(can_transition("IDLE", "TRIPLE_FORMED"))
        self.assertTrue(can_transition("TRIPLE_FORMED", "ENTERING"))
        self.assertTrue(can_transition("ENTERING", "ACTIVE"))
        self.assertTrue(can_transition("ACTIVE", "RESTORE_PENDING"))
        self.assertTrue(can_transition("RESTORE_PENDING", "CONTROLLED_CLOSE"))

    def test_invalid_transition_raises(self):
        with self.assertRaises(ValueError):
            require_transition(ROCKET2_STATE_IDLE, ROCKET2_STATE_ACTIVE)

    def test_infer_target_state(self):
        self.assertEqual(infer_target_state("OPEN"), ROCKET2_STATE_ENTERING)
        self.assertEqual(infer_target_state("MANAGE"), ROCKET2_STATE_ACTIVE)
        self.assertEqual(infer_target_state("RESTORE"), ROCKET2_STATE_RESTORE_PENDING)
        self.assertEqual(infer_target_state("CLOSE"), ROCKET2_STATE_CONTROLLED_CLOSE)