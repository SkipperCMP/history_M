import tempfile
import unittest
from pathlib import Path

from bootstrap.wiring import build_core_services
from contracts.events import EventType
from contracts.ids import CorrelationId
from real.intent_loop import emit_intent_events, evaluate_intent_from_status
from real.strategies.rocket_2_anchors_strategy import produce_intent_from_status


class TestRealRocket2AnchorsProducerV0704(unittest.TestCase):
    def test_producer_noop_when_safe_mode_degraded(self):
        intent = produce_intent_from_status(
            ts_utc="2026-03-04T00:00:00+00:00",
            status={
                "safe_mode_v2": {"status": "DEGRADED"},
                "real_strategy_signal": {"action": "OPEN", "params": {"symbol": "BTCUSDT"}},
            },
        )
        self.assertEqual(intent, None)

    def test_producer_creates_intent_and_emits_events(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            status = {
                "safe_mode_v2": {"status": "NORMAL"},
                "real_strategy_signal": {
                    "action": "OPEN",
                    "params": {"symbol": "BTCUSDT", "qty": 0.001},
                    "explain": {"why": "test-signal"},
                },
            }

            intent = produce_intent_from_status(
                ts_utc="2026-03-04T00:00:00+00:00",
                status=status,
            )
            self.assertIsNotNone(intent)
            self.assertEqual(intent.strategy_id, "rocket_2_anchors")

            ev = evaluate_intent_from_status(
                intent=intent,
                status=status,
                policy_allowed=True,
                armed=True,
                manual_confirm=False,
            )
            self.assertEqual(ev.stage, "NEED_CONFIRM")

            cid = CorrelationId.new()
            emit_intent_events(storage=services.storage, intent=intent, evaluation=ev, correlation_id=cid)

            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 2)

            e_created = events[-2]
            e_eval = events[-1]

            self.assertEqual(e_created.type, EventType.REAL_INTENT_CREATED.value)
            self.assertEqual(e_created.payload.get("strategy_id"), "rocket_2_anchors")

            self.assertEqual(e_eval.type, EventType.REAL_INTENT_EVALUATED.value)
            self.assertEqual(e_eval.payload.get("stage"), "NEED_CONFIRM")