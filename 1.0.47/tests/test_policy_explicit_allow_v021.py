import unittest

from contracts.policy import PolicyQuery
from policy.evaluator import evaluate


class TestPolicyExplicitAllowV021(unittest.TestCase):
    def test_read_snapshot_is_allowed(self):
        res = evaluate(PolicyQuery(action="READ_SNAPSHOT", initiator="ui"))
        self.assertTrue(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_ALLOW_READ_ONLY")

    def test_read_state_is_still_denied(self):
        res = evaluate(PolicyQuery(action="READ_STATE", initiator="ui"))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_DENY_BY_DEFAULT")
