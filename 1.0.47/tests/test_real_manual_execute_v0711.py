import json
import tempfile
import unittest
from pathlib import Path

from real.manual_execute import is_intent_execution_permitted


class TestRealManualExecuteV0711(unittest.TestCase):
    def test_execution_permit_token_happy_path(self):
        with tempfile.TemporaryDirectory() as td:
            rr = Path(td)
            d = rr / "execute"
            d.mkdir(parents=True, exist_ok=True)
            intent_id = "intent_abc"
            p = d / f"{intent_id}.json"
            p.write_text(json.dumps({"intent_id": intent_id, "actor": "human", "ts_utc": "2026-03-05T00:00:00+00:00", "allow": True}) + "\n", encoding="utf-8")

            ok, src, det = is_intent_execution_permitted(runtime_root=str(rr), intent_id=intent_id)
            self.assertTrue(ok)
            self.assertEqual(src, "token_file")
            self.assertTrue(str(det.get("path", "")).endswith(f"execute/{intent_id}.json") or str(det.get("path", "")).endswith(f"execute\\{intent_id}.json"))

    def test_execution_permit_token_missing(self):
        with tempfile.TemporaryDirectory() as td:
            rr = Path(td)
            ok, src, det = is_intent_execution_permitted(runtime_root=str(rr), intent_id="intent_missing")
            self.assertFalse(ok)
            self.assertEqual(src, "missing")
            self.assertIn("execute", str(det.get("path", "")))