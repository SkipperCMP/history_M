import unittest

from policy.trace.trace_store import TraceStore


class TestPolicyTraceStoreNormalizationV0516(unittest.TestCase):
    def test_trace_store_add_normalizes_minimum_keys(self):
        tr = TraceStore()
        tr.add({"action": "READ_SNAPSHOT", "initiator": "ui", "decision": "ALLOW", "reason_code": "POLICY_ALLOW_READ_ONLY", "details": {}})

        tail = tr.last(1)
        self.assertEqual(len(tail), 1)
        item = tail[0]

        self.assertIsInstance(item.get("trace_schema_version"), int)
        self.assertIsInstance(item.get("ts_utc"), str)

        self.assertEqual(item.get("action"), "READ_SNAPSHOT")
        self.assertEqual(item.get("initiator"), "ui")
        self.assertEqual(item.get("decision"), "ALLOW")
        self.assertEqual(item.get("reason_code"), "POLICY_ALLOW_READ_ONLY")
        self.assertIsInstance(item.get("details"), dict)

    def test_trace_store_add_handles_non_dict(self):
        tr = TraceStore()
        tr.add("oops")  # type: ignore[arg-type]
        item = tr.last(1)[0]
        self.assertEqual(item.get("action"), "UNKNOWN")
        self.assertEqual(item.get("reason_code"), "UNKNOWN")
        self.assertIsInstance(item.get("details"), dict)