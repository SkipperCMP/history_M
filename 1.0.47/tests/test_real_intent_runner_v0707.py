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


class TestRealIntentRunnerV0707(unittest.TestCase):
    def setUp(self):
        self._old = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old)

    def test_runner_emits_created_evaluated_confirmed_and_execution_events_when_token_present(self):
        os.environ["MB_REAL_SAFE_MODE"] = "1"
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ.pop("MB_REAL_MODE", None)

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            status = {
                "safe_mode_v2": {"status": "NORMAL"},
                "real_strategy_signal": {"action": "OPEN", "params": {"symbol": "BTCUSDT", "qty": 0.001}},
            }

            # Precompute intent_id to create deterministic confirm token.
            it = produce_intent_from_status(ts_utc="2026-03-04T00:00:00+00:00", status=status)
            self.assertIsNotNone(it)

            confirm_dir = runtime_root / "confirm"
            confirm_dir.mkdir(parents=True, exist_ok=True)
            token_path = confirm_dir / f"{it.intent_id}.json"
            token_path.write_text(
                json.dumps({"intent_id": it.intent_id, "actor": "human", "ts_utc": "2026-03-04T00:00:01+00:00"}) + "\n",
                encoding="utf-8",
            )

            execute_dir = runtime_root / "execute"
            execute_dir.mkdir(parents=True, exist_ok=True)
            execute_token_path = execute_dir / f"{it.intent_id}.json"
            execute_token_path.write_text(
                json.dumps({"intent_id": it.intent_id, "actor": "human", "ts_utc": "2026-03-04T00:00:02+00:00", "allow": True}) + "\n",
                encoding="utf-8",
            )

            rr = run_intent_cycle(
                storage=services.storage,
                runtime_root=str(runtime_root),
                ts_utc="2026-03-04T00:00:00+00:00",
                status=status,
                policy_allowed=True,
                armed=True,
            )
            self.assertTrue(rr.emitted)
            self.assertIsNotNone(rr.intent)
            self.assertIsNotNone(rr.evaluation)

            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 5)

            e_created = events[-5]
            e_eval = events[-4]
            e_conf = events[-3]
            e_req = events[-2]
            e_dec = events[-1]

            self.assertEqual(e_created.type, EventType.REAL_INTENT_CREATED.value)
            self.assertEqual(e_eval.type, EventType.REAL_INTENT_EVALUATED.value)
            self.assertEqual(e_conf.type, EventType.REAL_INTENT_CONFIRMED.value)

            self.assertEqual(e_req.type, EventType.REAL_EXECUTION_REQUESTED.value)
            self.assertEqual(e_dec.type, EventType.REAL_EXECUTION_DECIDED.value)
            self.assertEqual(e_dec.reason_code, RealExecutorReasonCode.SAFE_MODE_OBSERVABILITY_ONLY.value)

            self.assertEqual(e_conf.payload.get("intent_id"), it.intent_id)
            self.assertEqual(e_conf.payload.get("strategy_id"), "rocket_2_anchors")
            self.assertEqual(e_conf.payload.get("manual_confirm_source"), "token_file")
            mc_det = e_conf.payload.get("manual_confirm_details")
            self.assertTrue(isinstance(mc_det, dict))
            self.assertTrue(str(mc_det.get("path", "")).endswith(f"{it.intent_id}.json"))

            self.assertEqual(e_req.payload.get("intent_id"), it.intent_id)
            self.assertEqual(e_dec.payload.get("intent_id"), it.intent_id)

    def test_runner_emits_system_execution_for_bounded_autotrade(self):
        os.environ["MB_PANIC_STOP"] = "0"
        os.environ["MB_REAL_SAFE_MODE"] = "0"
        os.environ["MB_REAL_MODE"] = "skeleton"
        os.environ["MB_REAL_ARMED"] = "1"
        os.environ["MB_REAL_AUTOTRADE_ENABLED"] = "1"

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            status = {
                "safe_mode_v2": {"status": "NORMAL"},
                "real_risk_execution_gate": {"risk_reason_code": "RISK_OK"},
                "real_strategy_signal": {"action": "OPEN", "params": {"symbol": "BTCUSDT", "qty": 0.001}},
            }

            rr = run_intent_cycle(
                storage=services.storage,
                runtime_root=str(runtime_root),
                ts_utc="2026-03-04T00:00:00+00:00",
                status=status,
                policy_allowed=True,
                armed=True,
            )
            self.assertTrue(rr.emitted)
            self.assertIsNotNone(rr.intent)
            self.assertIsNotNone(rr.evaluation)
            self.assertEqual(rr.evaluation.reason_code, "AUTOTRADE_READY")
            self.assertEqual(rr.evaluation.manual_confirm, False)

            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 4)

            e_created = events[-4]
            e_eval = events[-3]
            e_req = events[-2]
            e_dec = events[-1]

            self.assertEqual(e_created.type, EventType.REAL_INTENT_CREATED.value)
            self.assertEqual(e_eval.type, EventType.REAL_INTENT_EVALUATED.value)
            self.assertEqual(e_req.type, EventType.REAL_EXECUTION_REQUESTED.value)
            self.assertEqual(e_dec.type, EventType.REAL_EXECUTION_DECIDED.value)
            self.assertEqual(e_dec.reason_code, RealExecutorReasonCode.REAL_SKELETON_ACCEPTED.value)

            self.assertEqual(e_req.payload.get("initiator"), "system")
            self.assertEqual((e_req.payload.get("params") or {}).get("strategy_id"), "rocket_2_anchors")
            self.assertEqual((e_req.payload.get("params") or {}).get("manual_confirm"), False)
            self.assertEqual(e_req.payload.get("exec_token_source"), "autotrade_loop")
            self.assertEqual(e_req.payload.get("risk_reason_code"), "RISK_OK")