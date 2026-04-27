import json
import unittest

from contracts.snapshots import CoreSnapshot
from scripts.ui_live import render_live_ui_from_snapshot


class TestUiExplainJsonV0212(unittest.TestCase):
    def test_explain_json_is_snapshot_status_only(self):
        status = {
            "policy_last_decision": {"decision": "DENY", "reason_code": "POLICY_DENY_BY_DEFAULT"},
            "policy_reason_registry": {
                "version": 1,
                "codes": {"POLICY_DENY_BY_DEFAULT": "Known action without explicit allow (deny-by-default)."},
            },
            "policy_trace_tail": [],
        }
        snap = CoreSnapshot(ts_utc="2026-01-01T00:00:00+00:00", status=status)

        out = render_live_ui_from_snapshot(snap, mode="explain", fmt="json")
        self.assertTrue(out.lstrip().startswith("{"))
        parsed = json.loads(out)
        self.assertEqual(parsed, status)
