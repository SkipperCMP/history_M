import unittest

from contracts.policy import PolicyQuery
from policy.evaluator import evaluate
from policy.trace.trace_store import TraceStore


class TestPolicyPrepV018(unittest.TestCase):
    def test_policy_deny_by_default_legacy(self):
        res = evaluate("REAL_EXECUTE")
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_DENY_BY_DEFAULT")
        self.assertEqual(res.details.get("action"), "REAL_EXECUTE")

    def test_policy_deny_by_default_query_and_trace(self):
        tr = TraceStore()
        res = evaluate(PolicyQuery(action="REAL_EXECUTE", initiator="human", context={"x": 1}), trace=tr)
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_DENY_BY_DEFAULT")
        items = tr.last(10)
        self.assertTrue(items)
        last = items[-1]
        self.assertEqual(last.get("action"), "REAL_EXECUTE")
        self.assertEqual(last.get("initiator"), "human")
        self.assertEqual(last.get("decision"), "DENY")
        self.assertEqual(last.get("reason_code"), "POLICY_DENY_BY_DEFAULT")
