import os
import unittest
from unittest.mock import patch

from contracts.real import ExecutionRequest
from real.executor import execute


class TestRealExecutorSkeletonV0600(unittest.TestCase):
    def setUp(self):
        self._old = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old)

    def _req(self, *, initiator: str, manual_confirm: bool, reason_code: str = "RISK_OK") -> ExecutionRequest:
        return ExecutionRequest(
            ts_utc="2026-02-27T00:00:00Z",
            command_id="cmd-1",
            initiator=initiator,
            action="PLACE_ORDER",
            params={"symbol": "TEST/USDT", "side": "BUY", "manual_confirm": manual_confirm, "exec_token": True},
            reason_code=reason_code,
        )

    def test_skeleton_denied_when_mode_disabled(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ.pop("MB_REAL_MODE", None)

        res = execute(self._req(initiator="human", manual_confirm=True))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_MODE_DISABLED")

    def test_skeleton_denied_when_not_armed(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ.pop("MB_REAL_ARMED", None)

        res = execute(self._req(initiator="human", manual_confirm=True))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_ARMING_REQUIRED")

    def test_skeleton_denied_without_manual_confirm(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"

        res = execute(self._req(initiator="human", manual_confirm=False))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_MANUAL_CONFIRM_REQUIRED")

    def test_skeleton_accepts_when_armed_and_manual_confirm(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"

        res = execute(self._req(initiator="human", manual_confirm=True))
        self.assertTrue(res.allowed)
        self.assertEqual(res.status, "ACCEPTED")
        self.assertEqual(res.reason_code, "REAL_SKELETON_ACCEPTED")

    def test_skeleton_denied_when_risk_reason_code_unknown(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"

        res = execute(self._req(initiator="human", manual_confirm=True, reason_code="SOME_UNKNOWN_RISK_CODE"))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_RISK_REASON_UNKNOWN")
        self.assertEqual((res.details or {}).get("risk_reason_code"), "SOME_UNKNOWN_RISK_CODE")
        self.assertEqual((res.details or {}).get("known"), False)

    def test_skeleton_denied_when_risk_reason_code_is_non_ok(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"

        res = execute(self._req(initiator="human", manual_confirm=True, reason_code="RISK_DATA_STALE"))
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_RISK_DENIED")
        self.assertEqual((res.details or {}).get("risk_reason_code"), "RISK_DATA_STALE")
        self.assertTrue(isinstance((res.details or {}).get("risk_reason_description"), str))

    def test_controlled_live_submits_order_when_gates_open(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"

        class _Adapter:
            def place_order(self, payload):
                return {"symbol": payload.get("symbol"), "status": "FILLED", "clientOrderId": payload.get("newClientOrderId")}

        req = ExecutionRequest(
            ts_utc="2026-02-27T00:00:00Z",
            command_id="cmd-live-1",
            initiator="human",
            action="OPEN",
            params={"symbol": "BTCUSDT", "qty": 0.001, "manual_confirm": True, "exec_token": True},
            reason_code="RISK_OK",
        )
        with patch("real.executor._build_binance_spot_adapter", return_value=_Adapter()):
            res = execute(req)

        self.assertTrue(res.allowed)
        self.assertEqual(res.reason_code, "REAL_LIVE_ORDER_SUBMITTED")
        self.assertEqual((res.details or {}).get("adapter"), "binance_spot")
        self.assertEqual(((res.details or {}).get("order_payload") or {}).get("symbol"), "BTCUSDT")

    def test_controlled_live_denied_when_payload_invalid(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "binance_spot"
        os.environ["MB_REAL_ARMED"] = "1"

        req = ExecutionRequest(
            ts_utc="2026-02-27T00:00:00Z",
            command_id="cmd-2",
            initiator="human",
            action="OPEN",
            params={"manual_confirm": True, "exec_token": True},
            reason_code="RISK_OK",
        )
        res = execute(req)
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_ORDER_PAYLOAD_INVALID")

    def test_system_autotrade_denied_when_env_disabled(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ.pop("MB_REAL_AUTOTRADE_ENABLED", None)

        req = ExecutionRequest(
            ts_utc="2026-02-27T00:00:00Z",
            command_id="cmd-auto-1",
            initiator="system",
            action="OPEN",
            params={"symbol": "BTCUSDT", "qty": 0.001, "strategy_id": "rocket_2_anchors", "exec_token": True},
            reason_code="RISK_OK",
        )
        res = execute(req)
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_AUTOTRADE_DISABLED")

    def test_system_autotrade_skeleton_accepts_for_single_allowed_strategy(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ["MB_REAL_AUTOTRADE_ENABLED"] = "1"

        req = ExecutionRequest(
            ts_utc="2026-02-27T00:00:00Z",
            command_id="cmd-auto-2",
            initiator="system",
            action="OPEN",
            params={"symbol": "BTCUSDT", "qty": 0.001, "strategy_id": "rocket_2_anchors", "exec_token": True},
            reason_code="RISK_OK",
        )
        res = execute(req)
        self.assertTrue(res.allowed)
        self.assertEqual(res.reason_code, "REAL_SKELETON_ACCEPTED")

    def test_system_autotrade_denied_for_other_strategy(self):
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ["MB_REAL_AUTOTRADE_ENABLED"] = "1"

        req = ExecutionRequest(
            ts_utc="2026-02-27T00:00:00Z",
            command_id="cmd-auto-3",
            initiator="system",
            action="OPEN",
            params={"symbol": "BTCUSDT", "qty": 0.001, "strategy_id": "threshold_price", "exec_token": True},
            reason_code="RISK_OK",
        )
        res = execute(req)
        self.assertFalse(res.allowed)
        self.assertEqual(res.reason_code, "REAL_AUTOTRADE_STRATEGY_NOT_ALLOWED")