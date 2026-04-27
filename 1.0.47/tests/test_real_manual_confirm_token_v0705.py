import json
import tempfile
import unittest
from pathlib import Path

from real.intent_loop import create_intent, evaluate_intent_from_status_and_runtime
from real.manual_confirm import is_intent_confirmed


class TestRealManualConfirmTokenV0705(unittest.TestCase):
    def test_without_token_need_confirm(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            intent = create_intent(
                ts_utc="2026-03-04T00:00:00+00:00",
                strategy_id="rocket_2_anchors",
                action="OPEN",
                params={"symbol": "BTCUSDT"},
            )

            status = {"safe_mode_v2": {"status": "NORMAL"}}

            ev = evaluate_intent_from_status_and_runtime(
                intent=intent,
                status=status,
                runtime_root=str(runtime_root),
                policy_allowed=True,
                armed=True,
            )

            self.assertEqual(ev.stage, "NEED_CONFIRM")
            self.assertEqual(ev.reason_code, "MANUAL_CONFIRM_REQUIRED")
            self.assertEqual(ev.details.get("manual_confirm_source"), "missing")

    def test_with_token_ready(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            intent = create_intent(
                ts_utc="2026-03-04T00:00:00+00:00",
                strategy_id="rocket_2_anchors",
                action="OPEN",
                params={"symbol": "BTCUSDT"},
            )

            # Create token file
            confirm_dir = runtime_root / "confirm"
            confirm_dir.mkdir(parents=True, exist_ok=True)
            token_path = confirm_dir / f"{intent.intent_id}.json"
            token_path.write_text(
                json.dumps({"intent_id": intent.intent_id, "actor": "human", "ts_utc": "2026-03-04T00:00:01+00:00"}) + "\n",
                encoding="utf-8",
            )

            ok, src, details = is_intent_confirmed(runtime_root=str(runtime_root), intent_id=intent.intent_id)
            self.assertTrue(ok)
            self.assertEqual(src, "token_file")
            self.assertTrue(details.get("path"))

            status = {"safe_mode_v2": {"status": "NORMAL"}}

            ev = evaluate_intent_from_status_and_runtime(
                intent=intent,
                status=status,
                runtime_root=str(runtime_root),
                policy_allowed=True,
                armed=True,
            )

            self.assertEqual(ev.stage, "READY")
            self.assertEqual(ev.reason_code, "READY")
            self.assertEqual(ev.details.get("manual_confirm_source"), "token_file")