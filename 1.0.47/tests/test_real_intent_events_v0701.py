import json
import tempfile
import unittest
from pathlib import Path

from bootstrap.wiring import build_core_services
from contracts.events import EventType
from contracts.ids import CorrelationId
from real.intent_loop import create_intent, evaluate_intent, emit_intent_events


class TestRealIntentEventsV0701(unittest.TestCase):
    def test_intent_events_are_written_and_readable(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            it = create_intent(
                ts_utc="2026-03-04T00:00:00+00:00",
                strategy_id="rocket_2_anchors",
                action="OPEN",
                params={"symbol": "BTCUSDT", "qty": 0.001},
            )
            ev = evaluate_intent(
                intent=it,
                safe_mode=False,
                policy_allowed=True,
                armed=True,
                manual_confirm=False,
            )

            cid = CorrelationId.new()
            emit_intent_events(storage=services.storage, intent=it, evaluation=ev, correlation_id=cid)

            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 2)

            # last two should be our intent events (written sequentially).
            e_created = events[-2]
            e_eval = events[-1]

            self.assertEqual(e_created.type, EventType.REAL_INTENT_CREATED.value)
            self.assertEqual(e_created.source, "REAL")
            self.assertEqual(e_created.reason_code, "OK")
            self.assertEqual(e_created.correlation_id, cid.value)
            self.assertTrue(isinstance(e_created.payload, dict))
            self.assertEqual(e_created.payload.get("intent_id"), it.intent_id)

            self.assertEqual(e_eval.type, EventType.REAL_INTENT_EVALUATED.value)
            self.assertEqual(e_eval.source, "REAL")
            self.assertEqual(e_eval.reason_code, ev.reason_code)
            self.assertEqual(e_eval.correlation_id, cid.value)
            self.assertTrue(isinstance(e_eval.payload, dict))
            self.assertEqual(e_eval.payload.get("intent_id"), it.intent_id)
            self.assertEqual(e_eval.payload.get("stage"), ev.stage)
            self.assertEqual(bool(e_eval.payload.get("allowed")), False)