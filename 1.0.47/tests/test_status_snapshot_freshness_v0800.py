import tempfile
import unittest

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


class TestStatusSnapshotFreshnessV0800(unittest.TestCase):
    def test_status_includes_snapshot_age_and_notifications(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            # Snapshot is 120 seconds old relative to dummy "now".
            storage.write_snapshot(
                CoreSnapshot(
                    ts_utc="2026-03-05T00:00:00+00:00",
                    status={"hello": "world"},
                )
            )

            services = CoreServices(clock=_DummyClock("2026-03-05T00:02:00+00:00"), storage=storage)
            s = StatusService(services)
            res = s.get_latest_snapshot()

            self.assertIsNotNone(res.snapshot)
            snap = res.snapshot
            self.assertIsNotNone(snap)

            st = snap.status
            self.assertIn("now_utc", st)
            self.assertIn("clock_source", st)

            # Freshness surface (0.8.0)
            self.assertIn("snapshot_age_sec", st)
            self.assertIn("snapshot_age_bucket", st)
            self.assertIn("snapshot_age_threshold_sec", st)

            self.assertEqual(st["snapshot_age_sec"], 120)
            self.assertEqual(st["snapshot_age_bucket"], "STALE")

            # Notifications surface (0.8.0)
            self.assertIn("notifications", st)
            self.assertIsInstance(st["notifications"], list)

            # Expect at least SNAPSHOT_STALE notification in stale scenario.
            codes = [n.get("code") for n in st["notifications"] if isinstance(n, dict)]
            self.assertIn("SNAPSHOT_STALE", codes)