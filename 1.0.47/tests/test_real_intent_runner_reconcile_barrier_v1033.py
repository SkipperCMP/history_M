import json
import os
import tempfile
import unittest
from pathlib import Path

from bootstrap.wiring import build_core_services
from contracts.events import EventType
from contracts.real import RealExecutorReasonCode
from real.intent_runner import run_intent_cycle
from real.strategies.rocket_2_anchors_strategy import produce_intent_from_status
from real.strategy_runtime import StrategyInstanceState, StrategyRecoveryView
from real.strategy_state_store import save_instance_state


class TestRealIntentRunnerReconcileBarrierV1033(unittest.TestCase):
    def setUp(self):
        self._old = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old)

    def _write_manual_tokens(self, runtime_root: Path, intent_id: str) -> None:
        confirm_dir = runtime_root / "confirm"
        confirm_dir.mkdir(parents=True, exist_ok=True)
        (confirm_dir / f"{intent_id}.json").write_text(
            json.dumps({"intent_id": intent_id, "actor": "human", "ts_utc": "2026-03-28T10:00:01Z"}) + "\n",
            encoding="utf-8",
        )

        execute_dir = runtime_root / "execute"
        execute_dir.mkdir(parents=True, exist_ok=True)
        (execute_dir / f"{intent_id}.json").write_text(
            json.dumps({"intent_id": intent_id, "actor": "human", "ts_utc": "2026-03-28T10:00:02Z", "allow": True}) + "\n",
            encoding="utf-8",
        )

    def test_manage_execution_is_blocked_when_persisted_recovery_is_not_ready(self):
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            save_instance_state(
                str(runtime_root),
                StrategyInstanceState(
                    instance_id="inst-r2a",
                    strategy_id="rocket_2_anchors",
                    state="ACTIVE",
                    symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT", "anchor_b": "BNBUSDT"},
                    owned_assets=["ETH", "BTC", "BNB"],
                    recovery=StrategyRecoveryView(
                        reconcile_status="PENDING",
                        safe_to_resume=False,
                        owned_confidence=0.0,
                        external_mutation_detected=False,
                        recommended_action="RUN_RECONCILE_BEFORE_RESUME",
                        details={"source": "seed"},
                    ),
                    last_updated_utc="2026-03-28T10:00:00Z",
                ),
            )

            status = {
                "safe_mode_v2": {"status": "NORMAL"},
                "real_risk_execution_gate": {"risk_reason_code": "RISK_OK"},
                "real_strategy_signal": {
                    "action": "MANAGE",
                    "instance_id": "inst-r2a",
                    "params": {
                        "instance_id": "inst-r2a",
                        "symbols": {
                            "rocket": "ETHUSDT",
                            "anchor_a": "BTCUSDT",
                            "anchor_b": "BNBUSDT",
                        },
                    },
                },
            }

            it = produce_intent_from_status(
                ts_utc="2026-03-28T10:00:00Z",
                status=status,
                runtime_root=str(runtime_root),
            )
            self.assertIsNotNone(it)
            self._write_manual_tokens(runtime_root, it.intent_id)

            rr = run_intent_cycle(
                storage=services.storage,
                runtime_root=str(runtime_root),
                ts_utc="2026-03-28T10:00:00Z",
                status=status,
                policy_allowed=True,
                armed=True,
            )

            self.assertTrue(rr.emitted)
            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 5)

            e_req = events[-2]
            e_dec = events[-1]

            self.assertEqual(e_req.type, EventType.REAL_EXECUTION_REQUESTED.value)
            self.assertEqual(e_dec.type, EventType.REAL_EXECUTION_DECIDED.value)
            self.assertFalse(e_req.payload.get("reconcile_gate_ok"))
            self.assertEqual(e_req.payload.get("reconcile_gate_source"), "persisted_recovery")

            det = e_req.payload.get("reconcile_gate_details") or {}
            self.assertEqual(det.get("instance_id"), "inst-r2a")
            self.assertEqual(det.get("reconcile_status"), "PENDING")

            self.assertEqual(e_dec.reason_code, RealExecutorReasonCode.REAL_RECONCILE_REQUIRED.value)
            self.assertFalse(e_dec.payload.get("allowed"))
            self.assertEqual(
                ((e_dec.payload.get("details") or {}).get("reconcile_gate_details") or {}).get("reconcile_status"),
                "PENDING",
            )

    def test_manage_execution_is_allowed_when_persisted_recovery_is_ok(self):
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            save_instance_state(
                str(runtime_root),
                StrategyInstanceState(
                    instance_id="inst-r2a",
                    strategy_id="rocket_2_anchors",
                    state="ACTIVE",
                    symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT", "anchor_b": "BNBUSDT"},
                    owned_assets=["ETH", "BTC", "BNB"],
                    recovery=StrategyRecoveryView(
                        reconcile_status="OK",
                        safe_to_resume=True,
                        owned_confidence=1.0,
                        external_mutation_detected=False,
                        recommended_action="RESUME_STRATEGY",
                        details={"source": "reconcile"},
                    ),
                    last_updated_utc="2026-03-28T10:05:00Z",
                ),
            )

            status = {
                "safe_mode_v2": {"status": "NORMAL"},
                "real_risk_execution_gate": {"risk_reason_code": "RISK_OK"},
                "real_strategy_signal": {
                    "action": "MANAGE",
                    "instance_id": "inst-r2a",
                    "params": {
                        "instance_id": "inst-r2a",
                        "symbol": "ETHUSDT",
                        "qty": 0.001,
                        "symbols": {
                            "rocket": "ETHUSDT",
                            "anchor_a": "BTCUSDT",
                            "anchor_b": "BNBUSDT",
                        },
                    },
                },
            }

            it = produce_intent_from_status(
                ts_utc="2026-03-28T10:10:00Z",
                status=status,
                runtime_root=str(runtime_root),
            )
            self.assertIsNotNone(it)
            self._write_manual_tokens(runtime_root, it.intent_id)

            rr = run_intent_cycle(
                storage=services.storage,
                runtime_root=str(runtime_root),
                ts_utc="2026-03-28T10:10:00Z",
                status=status,
                policy_allowed=True,
                armed=True,
            )

            self.assertTrue(rr.emitted)
            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 5)

            e_req = events[-2]
            e_dec = events[-1]

            self.assertEqual(e_req.type, EventType.REAL_EXECUTION_REQUESTED.value)
            self.assertTrue(e_req.payload.get("reconcile_gate_ok"))
            self.assertEqual(e_req.payload.get("reconcile_gate_source"), "persisted_recovery")
            self.assertEqual(
                (e_req.payload.get("reconcile_gate_details") or {}).get("reconcile_status"),
                "OK",
            )

            self.assertEqual(e_dec.type, EventType.REAL_EXECUTION_DECIDED.value)
            self.assertEqual(e_dec.reason_code, RealExecutorReasonCode.REAL_SKELETON_ACCEPTED.value)
            self.assertTrue(e_dec.payload.get("allowed"))