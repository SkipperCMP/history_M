import json
import unittest

from contracts.snapshots import CoreSnapshot
from scripts.ui_live import render_live_ui_from_snapshot


class TestUiExplainLimitV0213(unittest.TestCase):
    def _make_snap(self, n: int) -> CoreSnapshot:
        status = {
            "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
            "policy_reason_registry": {
                "version": 1,
                "codes": {"POLICY_DENY_BY_DEFAULT": "Known action without explicit allow (deny-by-default)."},
            },
            "policy_trace_tail": [
                {
                    "action": f"A{i}",
                    "initiator": "system",
                    "decision": "DENY",
                    "reason_code": "POLICY_DENY_BY_DEFAULT",
                }
                for i in range(n)
            ],
        }
        return CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status)

    def test_explain_text_respects_limit(self):
        snap = self._make_snap(50)
        out = render_live_ui_from_snapshot(snap, mode="explain", limit=5)
        self.assertIn("items_total: 50", out)
        self.assertIn("items_shown: 5 (last 5)", out)

        item_lines = [ln for ln in out.splitlines() if ln.startswith("- ")]
        self.assertEqual(len(item_lines), 5)
        # last items should be shown
        self.assertIn("- A45 / system:", item_lines[0])
        self.assertIn("- A49 / system:", item_lines[-1])

    def test_explain_json_respects_limit_and_keeps_status_only(self):
        snap = self._make_snap(12)
        out = render_live_ui_from_snapshot(snap, mode="explain", fmt="json", limit=3)
        parsed = json.loads(out)

        self.assertIn("policy_trace_tail", parsed)
        self.assertEqual(len(parsed["policy_trace_tail"]), 3)
        self.assertEqual(parsed["policy_trace_tail"][0]["action"], "A9")
        self.assertEqual(parsed["policy_trace_tail"][-1]["action"], "A11")

        # no extra keys beyond snapshot.status
        self.assertEqual(set(parsed.keys()), set(snap.status.keys()))
