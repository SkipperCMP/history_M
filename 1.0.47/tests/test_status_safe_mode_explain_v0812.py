import unittest

from contracts.snapshots import CoreSnapshot
from core.services import CoreServices
from core.status_service import StatusService


class _DummyClock:
    def __init__(self, now_utc_iso: str) -> None:
        self._now = str(now_utc_iso)

    def now_utc_iso(self) -> str:
        return self._now


class _StorageWithSafeModeSnapshot:
    def read_snapshot(self):
        return CoreSnapshot(
            ts_utc="2026-03-09T00:00:00+00:00",
            status={
                "state_artifact_status": "OK",
                "snapshot_artifact_status": "OK",
                "policy_reason_registry": {
                    "version": 1,
                    "codes": {
                        "RISK_DATA_STALE": "Market data is stale; re-arm only after freshness is restored.",
                    },
                },
                "risk_precheck": {
                    "violations": [
                        {"reason_code": "RISK_DATA_STALE"},
                    ]
                },
            },
        )

    def read_state(self):
        return None

    def write_state(self, state):
        raise AssertionError("read-only test: write_state must not be called")

    def probe_state(self):
        return "MISSING"

    def append_event(self, event):
        raise AssertionError("read-only test: append_event must not be called")

    def iter_events(self, limit: int = 200):
        return []


class TestStatusSafeModeExplainV0812(unittest.TestCase):
    def test_status_includes_safe_mode_explain_surface(self):
        services = CoreServices(
            clock=_DummyClock("2026-03-09T00:01:00+00:00"),
            storage=_StorageWithSafeModeSnapshot(),
        )
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "OK")
        self.assertIsNotNone(res.snapshot)

        st = res.snapshot.status
        self.assertIn("safe_mode_explain", st)

        smx = st["safe_mode_explain"]
        self.assertEqual(smx["version"], 1)
        self.assertEqual(smx["status"], "DEGRADED")
        self.assertEqual(smx["primary_reason_code"], "RISK_DATA_STALE")
        self.assertEqual(
            smx["primary_reason_text"],
            "Market data is stale; re-arm only after freshness is restored.",
        )
        self.assertEqual(
            smx["recommended_operator_action"],
            "Verify market/risk inputs before re-arming REAL.",
        )
        self.assertIn("status=DEGRADED", smx["summary"])
        self.assertIn("primary=RISK_DATA_STALE", smx["summary"])
        self.assertEqual(len(smx["reasons"]), 1)
        self.assertEqual(smx["reasons"][0]["code"], "RISK_DATA_STALE")
        self.assertEqual(smx["reasons"][0]["severity"], "HARD")
        self.assertEqual(smx["reasons"][0]["count"], 1)
        self.assertEqual(smx["reasons"][0]["priority"], 4)