import unittest

from contracts.state import CoreState, StateArtifactStatus
from core.services import CoreServices
from core.status_service import StatusService


class _DummyClock:
    def __init__(self, now_utc_iso: str) -> None:
        self._now = str(now_utc_iso)

    def now_utc_iso(self) -> str:
        return self._now


class _StorageWithStateOnly:
    def read_snapshot(self):
        return None

    def read_state(self):
        return CoreState(schema_version=1, data={"boot_count": 1, "clock_mode": "SYSTEM"})

    def write_state(self, state):
        raise AssertionError("read-only test: write_state must not be called")

    def probe_state(self):
        return StateArtifactStatus.OK

    def append_event(self, event):
        raise AssertionError("read-only test: append_event must not be called")

    def iter_events(self, limit: int = 200):
        return []


class TestStatusColdStartDiagnosticsV0811(unittest.TestCase):
    def test_state_restored_includes_cold_start_diagnostics(self):
        services = CoreServices(
            clock=_DummyClock("2026-03-09T00:01:00+00:00"),
            storage=_StorageWithStateOnly(),
        )
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "STATE_RESTORED")
        self.assertIsNotNone(res.snapshot)

        st = res.snapshot.status
        self.assertIn("cold_start_diagnostics", st)

        cs = st["cold_start_diagnostics"]
        self.assertEqual(cs["version"], 1)
        self.assertEqual(cs["status"], "DEGRADED")
        self.assertEqual(cs["startup_path"], "STATE_RESTORED")
        self.assertEqual(cs["primary_reason_code"], "STATE_RESTORED")
        self.assertFalse(cs["snapshot_present"])
        self.assertTrue(cs["state_present"])
        self.assertFalse(cs["replay_used"])
        self.assertIsNone(cs["snapshot_artifact_status"])
        self.assertEqual(cs["state_artifact_status"], "OK")
        self.assertEqual(cs["blockers"], ["NO_SNAPSHOT"])
        self.assertIn("path=STATE_RESTORED", cs["summary"])
        self.assertIn("blockers=NO_SNAPSHOT", cs["summary"])