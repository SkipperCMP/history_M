import os
import tempfile
import unittest
from pathlib import Path

from bootstrap.wiring import build_core_services
from contracts.events import EventType
from real.intent_runner import run_intent_cycle


class TestRealIntentRunnerRegistryV1029(unittest.TestCase):
    def setUp(self):
        self._old = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old)

    def test_runner_uses_registered_handler_and_emits_instance_aware_intent(self):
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
                "real_strategy_signal": {
                    "action": "OPEN",
                    "params": {
                        "symbols": {
                            "rocket": "ETHUSDT",
                            "anchor_a": "BTCUSDT",
                            "anchor_b": "BNBUSDT",
                        }
                    },
                },
            }

            rr = run_intent_cycle(
                storage=services.storage,
                runtime_root=str(runtime_root),
                ts_utc="2026-03-27T21:00:00Z",
                status=status,
                policy_allowed=True,
                armed=True,
            )

            self.assertTrue(rr.emitted)
            self.assertIsNotNone(rr.intent)
            self.assertEqual(rr.intent.strategy_id, "rocket_2_anchors")
            self.assertIn("instance_id", rr.intent.params)
            self.assertEqual(rr.intent.params["target_state"], "ENTERING")

            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 4)

            e_created = events[-4]
            self.assertEqual(e_created.type, EventType.REAL_INTENT_CREATED.value)
            self.assertEqual(e_created.payload["params"]["strategy_id"], "rocket_2_anchors")
            self.assertIn("instance_id", e_created.payload["params"])
            self.assertIn("client_order_id_prefix", e_created.payload["params"])