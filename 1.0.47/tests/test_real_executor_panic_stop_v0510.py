import os
import unittest

from contracts.real import ExecutionRequest
from real.executor import execute


class TestRealExecutorPanicStopV0510(unittest.TestCase):
    def setUp(self):
        self._old_panic = os.environ.get("MB_PANIC_STOP")
        self._old_safe = os.environ.get("MB_REAL_SAFE_MODE")

    def tearDown(self):
        if self._old_panic is None:
            os.environ.pop("MB_PANIC_STOP", None)
        else:
            os.environ["MB_PANIC_STOP"] = self._old_panic

        if self._old_safe is None:
            os.environ.pop("MB_REAL_SAFE_MODE", None)
        else:
            os.environ["MB_REAL_SAFE_MODE"] = self._old_safe

    def _req(self) -> ExecutionRequest:
        return ExecutionRequest(
            ts_utc="2026-02-26T00:00:00Z",
            command_id="cmd-1",
            initiator="system",
            action="PLACE_ORDER",
            params={"symbol": "TEST/USDT", "side": "BUY"},
            reason_code="RISK_OK",
        )

    def test_panic_stop_has_priority(self):
        os.environ["MB_PANIC_STOP"] = "1"
        os.environ["MB_REAL_SAFE_MODE"] = "1"

        res = execute(self._req())
        self.assertFalse(res.allowed)
        self.assertEqual(res.status, "DENIED")
        self.assertEqual(res.reason_code, "PANIC_STOP_ACTIVE")
        self.assertEqual(res.details.get("mode"), "panic-stop")

    def test_safe_mode_denies_by_default(self):
        os.environ.pop("MB_PANIC_STOP", None)
        os.environ["MB_REAL_SAFE_MODE"] = "1"

        res = execute(self._req())
        self.assertFalse(res.allowed)
        self.assertEqual(res.status, "DENIED")
        self.assertEqual(res.reason_code, "SAFE_MODE_OBSERVABILITY_ONLY")
        self.assertEqual(res.details.get("mode"), "safe-mode")