import unittest

from contracts.policy import PolicyQuery
from policy.evaluator import evaluate


class TestPolicyRealExecuteArmingV0600(unittest.TestCase):
    def test_real_execute_denied_by_default(self):
        res = evaluate(PolicyQuery(action="REAL_EXECUTE", initiator="human", context=None))
        self.assertFalse(res.allowed)

    def test_real_execute_denied_without_manual_confirm(self):
        res = evaluate(
            PolicyQuery(
                action="REAL_EXECUTE",
                initiator="human",
                context={"real_armed": True, "manual_confirm": False},
            )
        )
        self.assertFalse(res.allowed)

    def test_real_execute_allowed_only_when_armed_and_manual_confirm(self):
        res = evaluate(
            PolicyQuery(
                action="REAL_EXECUTE",
                initiator="human",
                context={"real_armed": True, "manual_confirm": True},
            )
        )
        self.assertTrue(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_ALLOW_REAL_ARMED")

    def test_real_execute_still_denied_for_non_human(self):
        res = evaluate(
            PolicyQuery(
                action="REAL_EXECUTE",
                initiator="system",
                context={"real_armed": True, "manual_confirm": True},
            )
        )
        self.assertFalse(res.allowed)

    def test_real_execute_allowed_for_bounded_autotrade_single_strategy(self):
        res = evaluate(
            PolicyQuery(
                action="REAL_EXECUTE",
                initiator="system",
                context={
                    "real_armed": True,
                    "autotrade_enabled": True,
                    "strategy_id": "rocket_2_anchors",
                },
            )
        )
        self.assertTrue(res.allowed)
        self.assertEqual(res.reason_code, "POLICY_ALLOW_REAL_AUTOTRADE")