import json
import tempfile
import unittest
from pathlib import Path

from contracts.events import Event, EVENT_SCHEMA_VERSION_V1, SimObservationReasonCode, SimTickReasonCode, SimTickSource, SimTickKind, SimSnapshotState, SystemBootReasonCode, SystemShutdownReasonCode, BootMode, SnapshotBuiltReasonCode, SnapshotKind, SnapshotVersion, SystemCorrelationId
from contracts.runtime import RuntimePaths
from infra.storage.file_runtime_io import FileRuntimeIO


class TestEventSchemaV1(unittest.TestCase):
    def test_from_dict_accepts_missing_schema_version_as_v1(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)
        self.assertEqual(ev.schema_version, EVENT_SCHEMA_VERSION_V1)

    def test_from_dict_accepts_system_shutdown_requested(self):
        d = {
            "ts_utc": "2026-02-27T00:00:00+00:00",
            "type": "SYSTEM_SHUTDOWN",
            "reason_code": SystemShutdownReasonCode.SYSTEM_SHUTDOWN_REQUESTED.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SYSTEM_SHUTDOWN.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)
        assert ev is not None
        self.assertEqual(ev.type, "SYSTEM_SHUTDOWN")
        self.assertEqual(ev.reason_code, SystemShutdownReasonCode.SYSTEM_SHUTDOWN_REQUESTED.value)

    def test_from_dict_rejects_naive_ts_utc(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        self.assertIsNone(Event.from_dict(d))

    def test_from_dict_rejects_non_utc_payload_timestamp(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T02:00:00+02:00",
            },
        }
        self.assertIsNone(Event.from_dict(d))

    def test_from_dict_rejects_system_boot_without_payload(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_system_boot_with_bad_payload_version(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 2,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_system_boot_with_unknown_boot_mode(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": "BROKEN_MODE",
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_system_boot_with_bad_runtime_root_hash_format(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "deadbeef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_system_boot_with_non_hex_runtime_root_hash(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "ZZZZZZZZZZZZZZZZ",  # non-hex
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        self.assertIsNone(Event.from_dict(d))

    def test_from_dict_rejects_system_boot_with_wrong_length_runtime_root_hash(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "deadbeef",  # too short
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        self.assertIsNone(Event.from_dict(d))

    def test_from_dict_rejects_unknown_reason_code_for_system_boot(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": "UNKNOWN_REASON",
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_accepts_snapshot_built_with_payload_v1(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SNAPSHOT_BUILT",
            "reason_code": SnapshotBuiltReasonCode.SNAPSHOT_BUILT_FULL_CYCLE.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_kind": SnapshotKind.STATUS_V1.value,
                "snapshot_version": SnapshotVersion.STATUS_V1.value,
                "events_count": 1,
                "ts_snapshot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)

    def test_from_dict_rejects_snapshot_built_with_unknown_snapshot_kind(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SNAPSHOT_BUILT",
            "reason_code": SnapshotBuiltReasonCode.SNAPSHOT_BUILT_FULL_CYCLE.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_kind": "BROKEN_KIND",
                "snapshot_version": 1,
                "events_count": 1,
                "ts_snapshot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_snapshot_built_with_unknown_snapshot_version(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SNAPSHOT_BUILT",
            "reason_code": SnapshotBuiltReasonCode.SNAPSHOT_BUILT_FULL_CYCLE.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_kind": SnapshotKind.STATUS_V1.value,
                "snapshot_version": 2,
                "events_count": 1,
                "ts_snapshot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_snapshot_built_without_payload(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SNAPSHOT_BUILT",
            "reason_code": "OK",
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_snapshot_built_with_bad_payload_version(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SNAPSHOT_BUILT",
            "reason_code": SnapshotBuiltReasonCode.SNAPSHOT_BUILT_FULL_CYCLE.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 2,
                "snapshot_kind": "STATUS_V1",
                "snapshot_version": 1,
                "events_count": 1,
                "ts_snapshot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_unknown_reason_code_for_snapshot_built(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SNAPSHOT_BUILT",
            "reason_code": "UNKNOWN_REASON",
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_kind": "STATUS_V1",
                "snapshot_version": 1,
                "events_count": 1,
                "ts_snapshot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_wrong_source_for_system_boot(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": SystemBootReasonCode.SYSTEM_BOOT_START.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_wrong_source_for_snapshot_built(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SNAPSHOT_BUILT",
            "reason_code": SnapshotBuiltReasonCode.SNAPSHOT_BUILT_FULL_CYCLE.value,
            "source": "SYSTEM",
            "correlation_id": SystemCorrelationId.CID_BUILD_SNAPSHOT.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_kind": "STATUS_V1",
                "snapshot_version": 1,
                "events_count": 1,
                "ts_snapshot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_wrong_source_for_sim_tick(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SIM_TICK.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.HEARTBEAT.value,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_unknown_schema_version(self):
        d = {
            "schema_version": 2,
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SYSTEM_BOOT",
            "reason_code": "OK",
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "boot_mode": BootMode.UNKNOWN.value,
                "runtime_root_hash": "0123456789abcdef",
                "ts_boot_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_unknown_event_type(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "UNKNOWN_EVENT_TYPE",
            "reason_code": "OK",
            "source": "CORE",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_unknown_reason_code_for_sim_observation(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": "UNKNOWN_REASON",
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_accepts_canonical_reason_code_for_sim_observation(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_observed_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)

    def test_from_dict_accepts_sim_observation_payload_v2(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_observed_utc": "2026-02-05T00:00:00+00:00",
                "latency_ms": 12,
                "symbol": "BTCUSDT",
                "price": 42000.5,
                "ohlc": {"open": 41900.0, "high": 42100.0, "low": 41850.0, "close": 42000.5, "tf": "1m"},
                "decision_trace_ref": "trace://sim/123",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)

    def test_from_dict_rejects_sim_observation_payload_v2_negative_latency(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_observed_utc": "2026-02-05T00:00:00+00:00",
                "latency_ms": -1,
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_observation_without_payload(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_observation_with_bad_payload_version(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 3,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_observed_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_accepts_sim_tick_with_payload_v1(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.HEARTBEAT.value,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)

    def test_from_dict_rejects_sim_tick_without_payload(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": "OK",
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_tick_with_bad_payload_version(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 2,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.HEARTBEAT.value,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_tick_with_unknown_tick_source(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": "UNKNOWN_SOURCE",
                "tick_kind": SimTickKind.HEARTBEAT.value,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_accepts_sim_tick_with_tick_kind_timer(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_TIMER.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.TIMER.value,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)

    def test_from_dict_accepts_sim_tick_with_tick_kind_external(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_EXTERNAL.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.EXTERNAL.value,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)

    def test_from_dict_rejects_sim_tick_with_unknown_tick_kind(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": "UNKNOWN_KIND",
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_tick_with_unknown_snapshot_state(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.HEARTBEAT.value,
                "snapshot_state": "BROKEN",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_tick_when_tick_kind_mismatches_reason_code(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.TIMER.value,
                "snapshot_state": SimSnapshotState.OK.value,
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_observation_when_snapshot_state_mismatches_reason_code(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_state": SimSnapshotState.NO_SNAPSHOT.value,
                "events_seen": 0,
                "ts_observed_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_rejects_sim_observation_with_unknown_snapshot_state(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_OBSERVATION",
            "reason_code": SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "snapshot_state": "BROKEN",
                "events_seen": 0,
                "ts_observed_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_from_dict_accepts_sim_payloads_with_canonical_snapshot_state(self):
        for ss in (
            SimSnapshotState.NO_SNAPSHOT.value,
            SimSnapshotState.REPLAYED.value,
            SimSnapshotState.OK.value,
        ):
            d_tick = {
                "ts_utc": "2026-02-05T00:00:00+00:00",
                "type": "SIM_TICK",
                "reason_code": SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
                "source": "SIM",
                "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                "why_not": None,
                "payload": {
                    "payload_version": 1,
                    "tick_source": SimTickSource.SIM.value,
                    "tick_kind": SimTickKind.HEARTBEAT.value,
                    "snapshot_state": ss,
                    "events_seen": 0,
                    "ts_tick_utc": "2026-02-05T00:00:00+00:00",
                },
            }
            self.assertIsNotNone(Event.from_dict(d_tick))

            expected_obs_rc_by_snapshot_state = {
                SimSnapshotState.NO_SNAPSHOT.value: SimObservationReasonCode.SIM_OBSERVATION_NO_SNAPSHOT.value,
                SimSnapshotState.REPLAYED.value: SimObservationReasonCode.SIM_OBSERVATION_REPLAYED.value,
                SimSnapshotState.OK.value: SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            }

            d_obs = {
                "ts_utc": "2026-02-05T00:00:00+00:00",
                "type": "SIM_OBSERVATION",
                "reason_code": expected_obs_rc_by_snapshot_state[ss],
                "source": "SIM",
                "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                "why_not": None,
                "payload": {
                    "payload_version": 1,
                    "snapshot_state": ss,
                    "events_seen": 0,
                    "ts_observed_utc": "2026-02-05T00:00:00+00:00",
                },
            }
            self.assertIsNotNone(Event.from_dict(d_obs))

    def test_from_dict_rejects_unknown_reason_code_for_sim_tick(self):
        d = {
            "ts_utc": "2026-02-05T00:00:00+00:00",
            "type": "SIM_TICK",
            "reason_code": "UNKNOWN_REASON",
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "tick_source": SimTickSource.SIM.value,
                "tick_kind": SimTickKind.HEARTBEAT.value,
                "snapshot_state": "OK",
                "events_seen": 0,
                "ts_tick_utc": "2026-02-05T00:00:00+00:00",
            },
        }
        ev = Event.from_dict(d)
        self.assertIsNone(ev)

    def test_append_event_writes_schema_version(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))
            ev = Event(
                ts_utc="2026-02-05T00:00:00+00:00",
                type="SYSTEM_BOOT",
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
            storage.append_event(ev)

            p = Path(td) / "events.jsonl"
            self.assertTrue(p.exists())

            line = p.read_text(encoding="utf-8").splitlines()[0]
            d = json.loads(line)
            self.assertEqual(int(d.get("schema_version")), EVENT_SCHEMA_VERSION_V1)

    def test_from_dict_accepts_sim_order_execution_position_payload_v1(self):
        from contracts.events import Event, SimOrderReasonCode, SimExecutionReasonCode, SimPositionReasonCode

        d_order = {
            "ts_utc": "2026-02-20T00:00:00+00:00",
            "type": "SIM_ORDER",
            "reason_code": SimOrderReasonCode.SIM_ORDER_CREATED.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SIM_ORDER.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "order_id": "ord_abcdefabcdef",
                "symbol": "BTCUSDT",
                "side": "BUY",
                "order_type": "MARKET",
                "status": "CREATED",
                "qty": 1.0,
                "limit_price": None,
                "ts_order_utc": "2026-02-20T00:00:00+00:00",
            },
        }
        self.assertIsNotNone(Event.from_dict(d_order))

        d_exec = {
            "ts_utc": "2026-02-20T00:00:00+00:00",
            "type": "SIM_EXECUTION",
            "reason_code": SimExecutionReasonCode.SIM_EXECUTION_FILLED.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SIM_EXECUTION.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "exec_id": "exe_abcdefabcdef",
                "order_id": "ord_abcdefabcdef",
                "symbol": "BTCUSDT",
                "side": "BUY",
                "qty": 1.0,
                "price": 100.0,
                "ts_exec_utc": "2026-02-20T00:00:00+00:00",
            },
        }
        self.assertIsNotNone(Event.from_dict(d_exec))

        d_pos = {
            "ts_utc": "2026-02-20T00:00:00+00:00",
            "type": "SIM_POSITION",
            "reason_code": SimPositionReasonCode.SIM_POSITION_OPENED.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SIM_POSITION.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "position_id": "pos_abcdefabcdef",
                "symbol": "BTCUSDT",
                "state": "OPEN",
                "qty": 1.0,
                "avg_price": 100.0,
                "ts_position_utc": "2026-02-20T00:00:00+00:00",
            },
        }
        self.assertIsNotNone(Event.from_dict(d_pos))