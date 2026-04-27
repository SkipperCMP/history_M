import unittest

from contracts.policy import (
    POLICY_REASON_CODE_REGISTRY_V1,
    is_known_policy_reason_code,
)
from contracts.real import (
    RISK_REASON_CODE_REGISTRY_V1,
    is_known_risk_reason_code,
)
from policy.evaluator import evaluate
from contracts.policy import PolicyQuery


class TestPolicyReasonRegistryV025(unittest.TestCase):
    def test_registry_contains_required_codes(self):
        required = {
            "POLICY_UNKNOWN_ACTION",
            "POLICY_DENY_BY_DEFAULT",
            "SAFE_HARD_LOCK",
            "POLICY_ALLOW_READ_ONLY",
            "POLICY_INTERNAL_UNKNOWN_REASON_CODE",
        }
        self.assertTrue(required.issubset(set(POLICY_REASON_CODE_REGISTRY_V1.keys())))

    def test_evaluator_emits_only_registered_reason_codes(self):
        r1 = evaluate(PolicyQuery(action="READ_SNAPSHOT", initiator="ui"))
        self.assertTrue(is_known_policy_reason_code(r1.reason_code))

        r2 = evaluate(PolicyQuery(action="READ_STATE", initiator="ui"))
        self.assertTrue(is_known_policy_reason_code(r2.reason_code))

        r3 = evaluate(PolicyQuery(action="SOME_NON_EXISTENT_ACTION", initiator="ui"))
        self.assertTrue(is_known_policy_reason_code(r3.reason_code))

        r4 = evaluate(PolicyQuery(action="REAL_EXECUTE", initiator="system", context={"safe_mode": "HARD_LOCK"}))
        self.assertTrue(is_known_policy_reason_code(r4.reason_code))
        self.assertEqual(r4.reason_code, "SAFE_HARD_LOCK")


class TestRiskReasonRegistryV052(unittest.TestCase):
    def test_registry_contains_required_codes(self):
        required = {
            "RISK_OK",
            "RISK_LIMIT_MAX_ORDERS_PER_MINUTE",
            "RISK_LIMIT_MAX_NOTIONAL_PER_ORDER",
            "RISK_LIMIT_MAX_POSITION_NOTIONAL",
            "RISK_LIMIT_MAX_DAILY_LOSS",
            "RISK_DATA_STALE",
            "RISK_FEED_LATENCY_HIGH",
            "RISK_INTERNAL_UNKNOWN_REASON_CODE",
        }
        self.assertTrue(required.issubset(set(RISK_REASON_CODE_REGISTRY_V1.keys())))

    def test_is_known_reason_code(self):
        self.assertTrue(is_known_risk_reason_code("RISK_OK"))
        self.assertTrue(is_known_risk_reason_code("RISK_DATA_STALE"))
        self.assertFalse(is_known_risk_reason_code("RISK_SOME_UNKNOWN_CODE"))