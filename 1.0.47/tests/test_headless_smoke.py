import unittest
import tempfile
from pathlib import Path

from scripts.headless_smoke import smoke_status


class TestHeadlessSmoke(unittest.TestCase):
    def test_smoke_no_runtime_writes_and_expected_reason(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root))

            # In an empty runtime directory, there is no persisted state or snapshot.
            self.assertEqual(reason, "NO_STATE")

            # Ensure no files were created (read-only behavior).
            created = list(runtime_root.rglob("*"))
            self.assertEqual(created, [], f"Smoke check must not create files, but created: {created}")


    def test_smoke_replayed_when_one_event_is_appended(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), append_one_event=True)

            self.assertEqual(reason, "REPLAYED")

            # Prove that the real FileRuntimeIO wrote an events artifact.
            self.assertTrue((runtime_root / "events.jsonl").exists())


    def test_smoke_full_cycle_returns_ok_and_writes_status(self):
        from bootstrap.wiring import build_core_services
        from bootstrap.app_context import build_app_context
        from contracts.events import Event, SnapshotBuiltReasonCode, SnapshotKind, SnapshotVersion

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), full_cycle=True)

            self.assertEqual(reason, "OK")

            self.assertTrue((runtime_root / "events.jsonl").exists())
            self.assertTrue((runtime_root / "status.json").exists())
            self.assertFalse((runtime_root / "status.json.tmp").exists())

            # Full-cycle must record SNAPSHOT_BUILT telemetry event with canonical payload.
            services = build_core_services(runtime_root=str(runtime_root))
            ctx = build_app_context(services)
            evs = ctx.status.get_recent_events(limit=10)
            self.assertEqual(evs.reason_code, "OK")
            self.assertTrue(len(evs.events) >= 1)

            last = evs.events[-1].to_dict()
            self.assertEqual(last.get("type"), "SNAPSHOT_BUILT")
            self.assertEqual(last.get("source"), "CORE")

            ev = Event.from_dict(last)
            self.assertIsNotNone(ev)

            self.assertEqual(ev.reason_code, SnapshotBuiltReasonCode.SNAPSHOT_BUILT_FULL_CYCLE.value)

            self.assertIsNotNone(ev.payload)
            self.assertEqual(int(ev.payload.get("payload_version")), 1)
            self.assertTrue(SnapshotKind.is_valid(ev.payload.get("snapshot_kind")))
            self.assertTrue(SnapshotVersion.is_valid(ev.payload.get("snapshot_version")))
            self.assertIsInstance(ev.payload.get("events_count"), int)
            self.assertTrue(isinstance(ev.payload.get("ts_snapshot_utc"), str) and ev.payload.get("ts_snapshot_utc"))

    def test_smoke_sim_tick_writes_canonical_event(self):
        from bootstrap.wiring import build_core_services
        from bootstrap.app_context import build_app_context
        from contracts.events import Event, SimTickReasonCode, SimTickKind, SimSnapshotState

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            # Run sim-tick scenario.
            reason = smoke_status(str(runtime_root), sim_tick=True)
            self.assertEqual(reason, "REPLAYED")

            # Read events through StatusService to prove end-to-end path.
            services = build_core_services(runtime_root=str(runtime_root))
            ctx = build_app_context(services)

            evs = ctx.status.get_recent_events(limit=10)
            self.assertEqual(evs.reason_code, "OK")
            self.assertTrue(len(evs.events) >= 1)

            last = evs.events[-1].to_dict()
            self.assertEqual(last.get("type"), "SIM_TICK")
            self.assertEqual(last.get("source"), "SIM")

            ev = Event.from_dict(last)
            self.assertIsNotNone(ev)

            self.assertEqual(ev.reason_code, SimTickReasonCode.SIM_TICK_HEARTBEAT.value)

            self.assertIsNotNone(ev.payload)
            self.assertEqual(int(ev.payload.get("payload_version")), 1)
            self.assertEqual(ev.payload.get("tick_source"), "SIM")
            self.assertEqual(ev.payload.get("tick_kind"), SimTickKind.HEARTBEAT.value)
            self.assertTrue(SimSnapshotState.is_valid(ev.payload.get("snapshot_state")))
            self.assertIsInstance(ev.payload.get("events_seen"), int)
            self.assertTrue(isinstance(ev.payload.get("ts_tick_utc"), str) and ev.payload.get("ts_tick_utc"))

    def test_smoke_sim_tick_emits_event_and_replayed(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), sim_tick=True)

            # sim_tick appends an event, so snapshot should be derived (REPLAYED).
            self.assertEqual(reason, "REPLAYED")

            # It should write events.jsonl, but must not write status.json.
            self.assertTrue((runtime_root / "events.jsonl").exists())
            self.assertFalse((runtime_root / "status.json").exists())
            self.assertFalse((runtime_root / "status.json.tmp").exists())

    def test_smoke_sim_observation_emits_event_and_replayed(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), sim_observation=True)

            self.assertEqual(reason, "REPLAYED")

            self.assertTrue((runtime_root / "events.jsonl").exists())
            self.assertFalse((runtime_root / "status.json").exists())
            self.assertFalse((runtime_root / "status.json.tmp").exists())

    def test_smoke_sim_observation_includes_latency_when_snapshot_exists(self):
        import json
        from contracts.events import Event

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            # First: produce a snapshot (status.json) via full cycle.
            reason1 = smoke_status(str(runtime_root), full_cycle=True)
            self.assertEqual(reason1, "OK")
            self.assertTrue((runtime_root / "status.json").exists())

            # Then: SIM observation should see snapshot and include latency_ms (optional v2 field).
            reason2 = smoke_status(str(runtime_root), sim_observation=True)
            self.assertEqual(reason2, "REPLAYED")

            p = runtime_root / "events.jsonl"
            self.assertTrue(p.exists())

            lines = p.read_text(encoding="utf-8").strip().splitlines()
            self.assertTrue(len(lines) >= 1)

            last_raw = json.loads(lines[-1])
            ev = Event.from_dict(last_raw)
            self.assertIsNotNone(ev)
            self.assertEqual(ev.type, "SIM_OBSERVATION")

            self.assertIsNotNone(ev.payload)
            self.assertEqual(int(ev.payload.get("payload_version")), 2)

            self.assertIn("latency_ms", ev.payload)
            self.assertIsInstance(ev.payload.get("latency_ms"), int)
            self.assertGreaterEqual(int(ev.payload.get("latency_ms")), 0)

    def test_smoke_sim_observation_writes_canonical_event(self):
        import json
        from contracts.events import Event, SimObservationReasonCode, SimSnapshotState

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), sim_observation=True)
            self.assertEqual(reason, "REPLAYED")

            p = runtime_root / "events.jsonl"
            self.assertTrue(p.exists())

            lines = p.read_text(encoding="utf-8").strip().splitlines()
            self.assertTrue(len(lines) >= 1)

            last_raw = json.loads(lines[-1])
            ev = Event.from_dict(last_raw)
            self.assertIsNotNone(ev)

            self.assertEqual(ev.type, "SIM_OBSERVATION")
            self.assertEqual(ev.source, "SIM")
            self.assertIn(
                ev.reason_code,
                {
                    SimObservationReasonCode.SIM_OBSERVATION_NO_SNAPSHOT.value,
                    SimObservationReasonCode.SIM_OBSERVATION_REPLAYED.value,
                    SimObservationReasonCode.SIM_OBSERVATION_OK.value,
                },
            )

            self.assertIsNotNone(ev.payload)
            self.assertEqual(int(ev.payload.get("payload_version")), 2)
            self.assertTrue(SimSnapshotState.is_valid(ev.payload.get("snapshot_state")))
            self.assertIsInstance(ev.payload.get("events_seen"), int)
            self.assertTrue(isinstance(ev.payload.get("ts_observed_utc"), str) and ev.payload.get("ts_observed_utc"))

    def test_smoke_sim_tick_timer_writes_canonical_event(self):
        from bootstrap.wiring import build_core_services
        from bootstrap.app_context import build_app_context
        from contracts.events import Event, SimTickKind

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), sim_tick_timer=True)
            self.assertEqual(reason, "REPLAYED")

            services = build_core_services(runtime_root=str(runtime_root))
            ctx = build_app_context(services)

            evs = ctx.status.get_recent_events(limit=10)
            self.assertEqual(evs.reason_code, "OK")
            self.assertTrue(len(evs.events) >= 1)

            last = evs.events[-1].to_dict()
            ev = Event.from_dict(last)
            self.assertIsNotNone(ev)

            self.assertEqual(ev.type, "SIM_TICK")
            self.assertEqual(ev.source, "SIM")
            self.assertIsNotNone(ev.payload)
            self.assertEqual(ev.payload.get("tick_kind"), SimTickKind.TIMER.value)

    def test_smoke_sim_tick_external_writes_canonical_event(self):
        from bootstrap.wiring import build_core_services
        from bootstrap.app_context import build_app_context
        from contracts.events import Event, SimTickKind

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), sim_tick_external=True)
            self.assertEqual(reason, "REPLAYED")

            services = build_core_services(runtime_root=str(runtime_root))
            ctx = build_app_context(services)

            evs = ctx.status.get_recent_events(limit=10)
            self.assertEqual(evs.reason_code, "OK")
            self.assertTrue(len(evs.events) >= 1)

            last = evs.events[-1].to_dict()
            ev = Event.from_dict(last)
            self.assertIsNotNone(ev)

            self.assertEqual(ev.type, "SIM_TICK")
            self.assertEqual(ev.source, "SIM")
            self.assertIsNotNone(ev.payload)
            self.assertEqual(ev.payload.get("tick_kind"), SimTickKind.EXTERNAL.value)

    def test_smoke_sim_pulse_timer_ticks_builds_snapshot_and_increases_events(self):
        import json
        from contracts.snapshots import CoreSnapshot

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), sim_pulse=3, sim_pulse_sleep_ms=0)
            self.assertEqual(reason, "OK")

            self.assertTrue((runtime_root / "events.jsonl").exists())
            self.assertTrue((runtime_root / "status.json").exists())

            raw = (runtime_root / "status.json").read_text(encoding="utf-8")
            d = json.loads(raw)
            snap = CoreSnapshot(ts_utc=d["ts_utc"], status=d["status"])
            self.assertTrue(isinstance(snap.ts_utc, str) and snap.ts_utc)

            events_count = int(snap.status.get("events_count", 0))
            # At least one event per pulse iteration (SIM_TICK).
            self.assertGreaterEqual(events_count, 3)
            self.assertTrue(isinstance(snap.status.get("now_utc"), str) and snap.status.get("now_utc"))

    def test_smoke_sim_pulse_emits_scoutnotes_when_strategy_enabled(self):
        from bootstrap.wiring import build_core_services
        from bootstrap.app_context import build_app_context

        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = smoke_status(str(runtime_root), sim_pulse=1, sim_strategy="noop")

            self.assertEqual(reason, "OK")
            self.assertTrue((runtime_root / "events.jsonl").exists())
            self.assertTrue((runtime_root / "status.json").exists())

            services = build_core_services(runtime_root=str(runtime_root))
            ctx = build_app_context(services)
            evs = ctx.status.get_recent_events(limit=200)
            self.assertEqual(evs.reason_code, "OK")

            types = [e.type for e in evs.events]
            self.assertIn("SIM_SCOUT_NOTE", types)