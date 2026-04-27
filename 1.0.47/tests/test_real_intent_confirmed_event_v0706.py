import json
import tempfile
import unittest
from pathlib import Path

from bootstrap.wiring import build_core_services
from contracts.events import EventType
from contracts.ids import CorrelationId
from real.intent_loop import create_intent, emit_intent_events, evaluate_intent_from_status_and_runtime


class TestRealIntentConfirmedEventV0706(unittest.TestCase):
    def test_confirmed_event_is_emitted_when_token_present(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            intent = create_intent(
                ts_utc="2026-03-04T00:00:00+00:00",
                strategy_id="rocket_2_anchors",
                action="OPEN",
                params={"symbol": "BTCUSDT"},
            )

            # Create deterministic confirm token.
            confirm_dir = runtime_root / "confirm"
            confirm_dir.mkdir(parents=True, exist_ok=True)
            token_path = confirm_dir / f"{intent.intent_id}.json"
            token_path.write_text(
                json.dumps({"intent_id": intent.intent_id, "actor": "human", "ts_utc": "2026-03-04T00:00:01+00:00"}) + "\n",
                encoding="utf-8",
            )

            status = {"safe_mode_v2": {"status": "NORMAL"}}

            ev = evaluate_intent_from_status_and_runtime(
                intent=intent,
                status=status,
                runtime_root=str(runtime_root),
                policy_allowed=True,
                armed=True,
            )
            self.assertEqual(ev.stage, "READY")
            self.assertTrue(ev.manual_confirm)

            cid = CorrelationId.new()
            emit_intent_events(storage=services.storage, intent=intent, evaluation=ev, correlation_id=cid)

            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(len(events) >= 3)

            e_created = events[-3]
            e_eval = events[-2]
            e_conf = events[-1]

            self.assertEqual(e_created.type, EventType.REAL_INTENT_CREATED.value)
            self.assertEqual(e_eval.type, EventType.REAL_INTENT_EVALUATED.value)
            self.assertEqual(e_conf.type, EventType.REAL_INTENT_CONFIRMED.value)

            self.assertEqual(e_conf.payload.get("intent_id"), intent.intent_id)
            self.assertEqual(e_conf.payload.get("strategy_id"), "rocket_2_anchors")
            self.assertEqual(e_conf.payload.get("manual_confirm_source"), "token_file")
            mc_det = e_conf.payload.get("manual_confirm_details")
            self.assertTrue(isinstance(mc_det, dict))
            self.assertTrue(str(mc_det.get("path", "")).endswith(f"{intent.intent_id}.json"))