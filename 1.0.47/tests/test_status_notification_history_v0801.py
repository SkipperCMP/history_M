import tempfile
import unittest

from contracts.events import Event, EventType, SystemBootReasonCode, SystemCorrelationId
from contracts.runtime import RuntimePaths
from contracts.snapshots import CoreSnapshot
from core.services import CoreServices
from core.status_service import StatusService
from infra.storage.file_runtime_io import FileRuntimeIO


class _DummyClock:
    def __init__(self, now_utc_iso: str) -> None:
        self._now = str(now_utc_iso)

    def now_utc_iso(self) -> str:
        return self._now


class TestStatusNotificationHistoryV0801(unittest.TestCase):
    def test_status_includes_notification_history_from_events(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-05T00:00:00+00:00",
                    status={"hello": "world"},
                )
            )

            storage.append_event(
                Event(
                    ts_utc="2026-03-05T00:00:01+00:00",
                    type=EventType.SYSTEM_BOOT.value,
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    payload={
                        "payload_version": 1,
                        "boot_mode": "APP",
                        "runtime_root_hash": "0000000000000000",
                        "ts_boot_utc": "2026-03-05T00:00:01+00:00",
                    },
                )
            )

            services = CoreServices(clock=_DummyClock("2026-03-05T00:02:00+00:00"), storage=storage)
            svc = StatusService(services)
            res = svc.get_latest_snapshot()

            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertIn("notification_history_limit", st)
            self.assertIn("notification_history", st)
            self.assertIsInstance(st["notification_history"], list)

            codes = [n.get("code") for n in st["notification_history"] if isinstance(n, dict)]
            self.assertIn("SYSTEM_BOOT", codes)

    def test_status_includes_centralized_observability_layer_surface(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-05T00:00:00+00:00",
                    status={
                        "hello": "world",
                        "snapshot_freshness": "STALE",
                    },
                )
            )

            storage.append_event(
                Event(
                    ts_utc="2026-03-05T00:00:01+00:00",
                    type=EventType.SYSTEM_BOOT.value,
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    payload={
                        "payload_version": 1,
                        "boot_mode": "APP",
                        "runtime_root_hash": "0000000000000000",
                        "ts_boot_utc": "2026-03-05T00:00:01+00:00",
                    },
                )
            )

            services = CoreServices(clock=_DummyClock("2026-03-05T00:02:00+00:00"), storage=storage)
            svc = StatusService(services)
            res = svc.get_latest_snapshot()

            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertIn("observability_layer", st)
            surf = st["observability_layer"]
            self.assertEqual(surf["version"], 1)
            self.assertEqual(surf["status"], "ATTENTION")
            self.assertEqual(surf["monitoring_status"], "ATTENTION")
            self.assertEqual(surf["cold_start_status"], "READY")
            self.assertEqual(surf["highest_notification_severity"], "INFO")
            self.assertEqual(surf["notifications_count"], 1)
            self.assertEqual(surf["activity_items_count"], 1)
            self.assertEqual(surf["incident_timeline_items"], 0)
            self.assertEqual(surf["recent_event_types"], [EventType.SYSTEM_BOOT.value])
            self.assertEqual(surf["recent_notification_codes"], ["SYSTEM_BOOT"])
            self.assertEqual(surf["focus_streams"], ["NOTIFICATIONS", "ACTIVITY", "MONITORING"])
            self.assertEqual(
                surf["sources"],
                [
                    "monitoring_state",
                    "cold_start_diagnostics",
                    "activity_feed_surface",
                    "incident_timeline",
                    "notification_history",
                    "journal_tail",
                ],
            )
            self.assertIn("notifications=INFO/1", surf["summary"])
            self.assertIn("activity=1", surf["summary"])

    def test_status_includes_human_readable_journal_tail_from_events(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-05T00:00:00+00:00",
                    status={"hello": "world"},
                )
            )

            storage.append_event(
                Event(
                    ts_utc="2026-03-05T00:00:01+00:00",
                    type=EventType.SYSTEM_BOOT.value,
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    payload={
                        "payload_version": 1,
                        "boot_mode": "APP",
                        "runtime_root_hash": "0000000000000000",
                        "ts_boot_utc": "2026-03-05T00:00:01+00:00",
                    },
                )
            )

            services = CoreServices(clock=_DummyClock("2026-03-05T00:02:00+00:00"), storage=storage)
            svc = StatusService(services)
            res = svc.get_latest_snapshot()

            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertIn("journal_tail_limit", st)
            self.assertIn("journal_tail", st)
            self.assertIsInstance(st["journal_tail"], list)
            self.assertGreaterEqual(len(st["journal_tail"]), 1)

            first = st["journal_tail"][0]
            self.assertEqual(first["event_type"], EventType.SYSTEM_BOOT.value)
            self.assertEqual(first["severity"], "INFO")
            self.assertIn("SYSTEM_BOOT started", first["summary"])

            self.assertIn("journal_export", st)
            self.assertIsInstance(st["journal_export"], dict)
            self.assertEqual(st["journal_export"].get("version"), 1)
            self.assertEqual(st["journal_export"].get("format"), "text/plain")
            self.assertEqual(st["journal_export"].get("generated_from"), "journal_tail")
            self.assertGreaterEqual(int(st["journal_export"].get("entries", 0)), 1)
            self.assertIn("SYSTEM_BOOT started", st["journal_export"].get("body", ""))