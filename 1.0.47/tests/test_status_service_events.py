import unittest

from contracts.events import Event, BootMode, EventType, SystemBootReasonCode, SystemCorrelationId
from contracts.state import CoreState, StateArtifactStatus
from contracts.snapshots import CoreSnapshot
from core.services import CoreServices
from core.status_service import StatusService
from core.clock.system_clock import SystemClock


class _EmptyStorage:
    def read_snapshot(self):
        return None

    def append_event(self, event):
        raise AssertionError("read-only test: append_event must not be called")

    def iter_events(self, limit: int = 200):
        return []

    def read_state(self):
        return None

    def write_state(self, state):
        raise AssertionError("read-only test: write_state must not be called")

    def probe_state(self):
        return StateArtifactStatus.MISSING


class TestStatusServiceEvents(unittest.TestCase):
    def test_recent_events_empty(self):
        services = CoreServices(clock=SystemClock(), storage=_EmptyStorage())
        svc = StatusService(services)

        res = svc.get_recent_events(limit=200)

        self.assertEqual(res.reason_code, "NO_EVENTS")
        self.assertEqual(res.events, [])

    def test_recent_events_bad_limit(self):
        services = CoreServices(clock=SystemClock(), storage=_EmptyStorage())
        svc = StatusService(services)

        res = svc.get_recent_events(limit=0)

        self.assertEqual(res.reason_code, "BAD_LIMIT")
        self.assertEqual(res.events, [])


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


class TestStatusServiceSnapshotReplay(unittest.TestCase):
    def test_latest_snapshot_replayed_from_events(self):
        ev = Event(
            ts_utc="2026-02-05T00:00:00+00:00",
            type=EventType.SYSTEM_BOOT.value,
            reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
            source="SYSTEM",
            correlation_id=SystemCorrelationId.CID_SMOKE_APPEND_ONE.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        )
        services = CoreServices(clock=SystemClock(), storage=_StorageWithEvents([ev]))
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "REPLAYED")
        self.assertIsNotNone(res.snapshot)
        self.assertEqual(res.snapshot.status.get("events_count"), 1)
        last = res.snapshot.status.get("last_event") or {}
        self.assertEqual(last.get("type"), "SYSTEM_BOOT")
        self.assertEqual(last.get("reason_code"), "SYSTEM_BOOT_START")


class _StorageWithState:
    def __init__(self, state: CoreState):
        self._state = state

    def read_snapshot(self):
        return None

    def read_state(self):
        return self._state

    def write_state(self, state):
        raise AssertionError("read-only test: write_state must not be called")

    def probe_state(self):
        return StateArtifactStatus.OK

    def append_event(self, event):
        raise AssertionError("read-only test: append_event must not be called")

    def iter_events(self, limit: int = 200):
        return []


class TestStatusServiceStateRestored(unittest.TestCase):
    def test_latest_snapshot_restored_from_state(self):
        st = CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "SYSTEM"})
        services = CoreServices(clock=SystemClock(), storage=_StorageWithState(st))
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "STATE_RESTORED")
        self.assertIsNotNone(res.snapshot)
        self.assertEqual(res.snapshot.status.get("state_schema_version"), 1)
        self.assertEqual((res.snapshot.status.get("state") or {}).get("boot_count"), 0)


class _StorageWithCorruptState(_EmptyStorage):
    def probe_state(self):
        return StateArtifactStatus.CORRUPT


class _StorageWithIncompatibleState(_EmptyStorage):
    def probe_state(self):
        self.last_state_reject_reason = "FUTURE_SCHEMA"
        self.last_state_observed_schema_version = 999
        return StateArtifactStatus.INCOMPATIBLE


class TestStatusServiceColdStartReasons(unittest.TestCase):
    def test_latest_snapshot_no_state(self):
        services = CoreServices(clock=SystemClock(), storage=_EmptyStorage())
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "NO_STATE")
        self.assertIsNone(res.snapshot)

    def test_latest_snapshot_corrupt_state(self):
        services = CoreServices(clock=SystemClock(), storage=_StorageWithCorruptState())
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "CORRUPT_STATE")
        self.assertIsNone(res.snapshot)

    def test_state_ok_always_has_schema_version(self):
        class _StorageWithStateAndSnapshot:
            def read_snapshot(self):
                # snapshot already claims OK but misses schema_version
                return CoreSnapshot(ts_utc="2026-02-11T00:00:00+00:00", status={
                    "state_artifact_status": StateArtifactStatus.OK
                })

            def probe_state(self):
                return StateArtifactStatus.OK

            def read_state(self):
                return CoreState(schema_version=1, data={"boot_count": 1, "clock_mode": "SYSTEM"})

            def iter_events(self, limit=200):
                return iter([])

        services = CoreServices(clock=SystemClock(), storage=_StorageWithStateAndSnapshot())
        svc = StatusService(services)

        res = svc.get_latest_snapshot()
        self.assertEqual(res.reason_code, "OK")
        self.assertIsNotNone(res.snapshot)
        self.assertEqual(res.snapshot.status["state_artifact_status"], "OK")
        self.assertIn("state_schema_version", res.snapshot.status)


class TestStatusServiceStateCompatibility(unittest.TestCase):
    def test_latest_snapshot_surfaces_state_incompatible_without_events(self):
        services = CoreServices(clock=SystemClock(), storage=_StorageWithIncompatibleState())
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "STATE_INCOMPATIBLE")
        self.assertIsNotNone(res.snapshot)
        self.assertEqual(res.snapshot.status.get("state_artifact_status"), "INCOMPATIBLE")
        self.assertEqual(res.snapshot.status.get("state_reject_reason"), "FUTURE_SCHEMA")
        self.assertEqual(res.snapshot.status.get("state_observed_schema_version"), 999)
        self.assertEqual(res.snapshot.status.get("state_supported_schema_version"), 1)
        self.assertTrue(isinstance(res.snapshot.status.get("hint"), str) and res.snapshot.status.get("hint"))
        cold = res.snapshot.status.get("cold_start_diagnostics") or {}
        self.assertEqual(cold.get("startup_path"), "STATE_INCOMPATIBLE")
        self.assertEqual(cold.get("status"), "BLOCKED")

    def test_latest_snapshot_replayed_events_keep_state_incompatible_diagnostics(self):
        ev = Event(
            ts_utc="2026-02-05T00:00:00+00:00",
            type=EventType.SYSTEM_BOOT.value,
            reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
            source="SYSTEM",
            correlation_id=SystemCorrelationId.CID_SMOKE_APPEND_ONE.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        )

        class _StorageWithEventsAndIncompatibleState(_StorageWithEvents):
            def probe_state(self):
                self.last_state_reject_reason = "FUTURE_SCHEMA"
                self.last_state_observed_schema_version = 999
                return StateArtifactStatus.INCOMPATIBLE

        services = CoreServices(clock=SystemClock(), storage=_StorageWithEventsAndIncompatibleState([ev]))
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "REPLAYED")
        self.assertIsNotNone(res.snapshot)
        self.assertEqual(res.snapshot.status.get("state_artifact_status"), "INCOMPATIBLE")
        self.assertEqual(res.snapshot.status.get("state_reject_reason"), "FUTURE_SCHEMA")
        self.assertEqual(res.snapshot.status.get("state_observed_schema_version"), 999)
        self.assertEqual(res.snapshot.status.get("state_supported_schema_version"), 1)


class TestStatusServiceInvariantValidation(unittest.TestCase):
    def test_snapshot_incompatible_without_reason_blocks_monitoring(self):
        class _StorageWithBrokenSnapshot(_EmptyStorage):
            def read_snapshot(self):
                return CoreSnapshot(
                    ts_utc="2026-03-20T00:00:00+00:00",
                    status={
                        "snapshot_artifact_status": "INCOMPATIBLE",
                        "state_artifact_status": "MISSING",
                    },
                )

        services = CoreServices(clock=SystemClock(), storage=_StorageWithBrokenSnapshot())
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "OK")
        self.assertIsNotNone(res.snapshot)
        inv = res.snapshot.status.get("invariant_validation") or {}
        self.assertEqual(inv.get("status"), "BLOCKED")
        self.assertEqual(inv.get("primary_reason_code"), "SNAPSHOT_INCOMPATIBLE_WITHOUT_REASON")
        self.assertIn("SNAPSHOT_INCOMPATIBLE_WITHOUT_REASON", inv.get("violations") or [])
        mon = res.snapshot.status.get("monitoring_state") or {}
        self.assertEqual(mon.get("status"), "BLOCKED")
        self.assertEqual(mon.get("primary_reason_code"), "SNAPSHOT_INCOMPATIBLE_WITHOUT_REASON")
        self.assertIn("INVARIANTS", mon.get("focus_areas") or [])

    def test_last_event_without_reason_surfaces_attention(self):
        class _StorageWithSilentLastEventSnapshot(_EmptyStorage):
            def read_snapshot(self):
                return CoreSnapshot(
                    ts_utc="2026-03-20T00:00:00+00:00",
                    status={
                        "state_artifact_status": "MISSING",
                        "last_event": {
                            "ts_utc": "2026-03-20T00:00:00+00:00",
                            "type": "SYSTEM_BOOT",
                            "reason_code": "",
                            "source": "SYSTEM",
                            "correlation_id": "CID_SMOKE_APPEND_ONE",
                            "why_not": None,
                        },
                    },
                )

        services = CoreServices(clock=SystemClock(), storage=_StorageWithSilentLastEventSnapshot())
        svc = StatusService(services)

        res = svc.get_latest_snapshot()

        self.assertEqual(res.reason_code, "OK")
        self.assertIsNotNone(res.snapshot)
        inv = res.snapshot.status.get("invariant_validation") or {}
        self.assertEqual(inv.get("status"), "ATTENTION")
        self.assertEqual(inv.get("primary_reason_code"), "LAST_EVENT_WITHOUT_REASON_CODE")
        self.assertIn("LAST_EVENT_WITHOUT_REASON_CODE", inv.get("violations") or [])
        mon = res.snapshot.status.get("monitoring_state") or {}
        self.assertEqual(mon.get("status"), "ATTENTION")
        self.assertEqual(mon.get("primary_reason_code"), "LAST_EVENT_WITHOUT_REASON_CODE")
        self.assertIn("INVARIANTS", mon.get("focus_areas") or [])