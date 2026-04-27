import unittest

from contracts.real import RealExecutorReasonCode


class TestRealExecutorReasonCodesRegistryV0516(unittest.TestCase):
    def test_real_executor_reason_codes_are_valid(self):
        self.assertTrue(RealExecutorReasonCode.is_valid("PANIC_STOP_ACTIVE"))
        self.assertTrue(RealExecutorReasonCode.is_valid("SAFE_MODE_OBSERVABILITY_ONLY"))
        self.assertTrue(RealExecutorReasonCode.is_valid("REAL_NOT_IMPLEMENTED"))

    def test_real_executor_unknown_is_invalid(self):
        self.assertFalse(RealExecutorReasonCode.is_valid("SOME_UNKNOWN_CODE"))