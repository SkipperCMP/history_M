import os
import unittest

from contracts.real import ExecutionRequest, RealExecutorReasonCode
from real.executor import execute


class TestRealExecutorExecTokenV0711(unittest.TestCase):
    def test_executor_denies_without_exec_token_when_gates_open(self):
        # Open the gates required to reach exec_token check.
        old = dict(os.environ)
        try:
            os.environ["MB_PANIC_STOP"] = "0"
            os.environ["MB_REAL_SAFE_MODE"] = "0"
            os.environ["MB_REAL_MODE"] = "binance_spot"
            os.environ["MB_REAL_ARMED"] = "1"

            req = ExecutionRequest(
                ts_utc="2026-03-05T00:00:00+00:00",
                command_id="exec::intent_abc",
                initiator="human",
                action="OPEN",
                params={"manual_confirm": True, "exec_token": False},
                reason_code="READY",
            )

            res = execute(req)
            self.assertFalse(res.allowed)
            self.assertEqual(res.reason_code, RealExecutorReasonCode.REAL_EXECUTE_TOKEN_REQUIRED.value)
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_executor_denies_system_autotrade_without_exec_token(self):
        old = dict(os.environ)
        try:
            os.environ["MB_PANIC_STOP"] = "0"
            os.environ["MB_REAL_SAFE_MODE"] = "0"
            os.environ["MB_REAL_MODE"] = "skeleton"
            os.environ["MB_REAL_ARMED"] = "1"
            os.environ["MB_REAL_AUTOTRADE_ENABLED"] = "1"

            req = ExecutionRequest(
                ts_utc="2026-03-05T00:00:00+00:00",
                command_id="exec::intent_autotrade",
                initiator="system",
                action="OPEN",
                params={"strategy_id": "rocket_2_anchors", "symbol": "BTCUSDT", "qty": 0.001, "exec_token": False},
                reason_code="RISK_OK",
            )

            res = execute(req)
            self.assertFalse(res.allowed)
            self.assertEqual(res.reason_code, RealExecutorReasonCode.REAL_EXECUTE_TOKEN_REQUIRED.value)
        finally:
            os.environ.clear()
            os.environ.update(old)