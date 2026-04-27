import unittest

from contracts.events import BootMode, Event, EventType, SystemBootReasonCode, SystemCorrelationId
from contracts.state import StateArtifactStatus
from core.clock.system_clock import SystemClock
from core.services import CoreServices
from core.status_service import StatusService


class _StorageWithEvents:
    def __init__(self, events):
        self._events = list(events)

    def read_snapshot(self):
        return None

    def append_event(self, event):
        raise AssertionError("read-only test: append_event must not be called")

    def iter_events(self, limit: int = 200):
        if limit <= 0:
            return []
        return self._events[-limit:]

    def read_state(self):
        return None

    def write_state(self, state):
        raise AssertionError("read-only test: write_state must not be called")

    def probe_state(self):
        return StateArtifactStatus.MISSING


class TestStatusExplainConsistencyV0817(unittest.TestCase):
    def test_status_includes_explain_consistency_surface(self):
        ev = Event(
            ts_utc="2026-03-10T00:00:00+00:00",
            type=EventType.SYSTEM_BOOT.value,
            reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
            source="SYSTEM",
            correlation_id=SystemCorrelationId.CID_SMOKE_APPEND_ONE.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-03-10T00:00:00+00:00",
            },
        )
        services = CoreServices(clock=SystemClock(), storage=_StorageWithEvents([ev]))
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "REPLAYED")
        self.assertIsNotNone(res.snapshot)

        st = res.snapshot.status
        self.assertIn("explain_consistency", st)

        ec = st["explain_consistency"]
        self.assertEqual(ec["version"], 1)
        self.assertEqual(ec["status"], "ATTENTION")
        self.assertEqual(ec["primary_reason_code"], "REPLAY_USED_WITHOUT_ARTIFACTS")
        self.assertEqual(ec["issue_count"], 1)
        self.assertEqual(ec["issues"], ["REPLAY_USED_WITHOUT_ARTIFACTS"])
        self.assertEqual(
            ec["recommended_operator_action"],
            "Review explain surfaces for consistency before trusting operator diagnostics: REPLAY_USED_WITHOUT_ARTIFACTS.",
        )
        self.assertEqual(
            ec["surfaces_checked"],
            [
                "safe_mode_explain",
                "operator_status_overview",
                "incident_replay_readiness",
                "replay_analysis",
                "incident_mode",
                "incident_timeline",
            ],
        )
        self.assertIn("status=ATTENTION", ec["summary"])
        self.assertIn("issues=1", ec["summary"])
        self.assertIn("irr=UNAVAILABLE", ec["summary"])