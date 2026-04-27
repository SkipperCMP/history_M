import unittest

from contracts.policy import CAPABILITY_MATRIX_V1, PolicyQuery
from policy.evaluator import evaluate


class TestPolicyCapabilityMatrixV020(unittest.TestCase):
    def test_unknown_action_is_denied_with_unknown_reason(self):
        res = evaluate("SOME_UNKNOWN_ACTION")
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_UNKNOWN_ACTION")

    def test_known_actions_follow_matrix_and_defaults(self):
        for action in CAPABILITY_MATRIX_V1:
            res = evaluate(PolicyQuery(action=action))
            if action in ("READ_SNAPSHOT", "READ_TRACE_TAIL"):
                self.assertTrue(res.allowed)
                self.assertEqual(res.reason_code, "POLICY_ALLOW_READ_ONLY")
            else:
                self.assertFalse(res.allowed)
                self.assertEqual(res.reason_code, "POLICY_DENY_BY_DEFAULT")

