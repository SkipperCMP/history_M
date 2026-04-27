import unittest

from contracts.policy import PolicyQuery
from policy.evaluator import evaluate


class TestPolicyPriorityResolverV0214(unittest.TestCase):
    def test_safe_hard_lock_denies_known_non_read_only_action(self):
        res = evaluate(PolicyQuery(action="REAL_EXECUTE", initiator="system", context={"safe_mode": "HARD_LOCK"}))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "SAFE_HARD_LOCK")

    def test_safe_hard_lock_does_not_block_read_snapshot(self):
        res = evaluate(PolicyQuery(action="READ_SNAPSHOT", initiator="ui", context={"safe_mode": "HARD_LOCK"}))
        self.assertTrue(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_ALLOW_READ_ONLY")

    def test_unknown_action_still_reports_unknown_action_even_with_safe_mode(self):
        res = evaluate(PolicyQuery(action="SOME_UNKNOWN_ACTION", initiator="ui", context={"safe_mode": "HARD_LOCK"}))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_UNKNOWN_ACTION")
