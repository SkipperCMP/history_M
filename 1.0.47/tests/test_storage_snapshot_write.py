import tempfile
import unittest
from pathlib import Path

from contracts.runtime import RuntimePaths
from contracts.snapshots import CoreSnapshot
from infra.storage.file_runtime_io import FileRuntimeIO
from contracts.state import CoreState


class TestStorageSnapshotWrite(unittest.TestCase):
    def test_write_snapshot_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))
            snap = CoreSnapshot(
                ts_utc="2026-02-05T00:00:00+00:00",
                status={"hello": "world", "n": 1},
            )

            storage.write_snapshot(snap)

            status_path = Path(td) / "status.json"
            tmp_path = Path(td) / "status.json.tmp"

            self.assertTrue(status_path.exists())
            self.assertFalse(tmp_path.exists())

            back = storage.read_snapshot()
            self.assertIsNotNone(back)
            self.assertEqual(back.ts_utc, snap.ts_utc)
            self.assertEqual(back.status, snap.status)

    def test_read_snapshot_applies_migration_v0_to_v1(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            # v0 snapshot: no schema_version (legacy).
            (Path(td) / "status.json").write_text(
                '{"ts_utc":"2026-02-05T00:00:00+00:00","status":{"hello":"world","n":1}}\n',
                encoding="utf-8",
            )

            back = storage.read_snapshot()
            self.assertIsNotNone(back)
            self.assertEqual(back.schema_version, 1)
            self.assertEqual(back.ts_utc, "2026-02-05T00:00:00+00:00")
            self.assertEqual(back.status, {"hello": "world", "n": 1})

    def test_write_state_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))
            st = CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "SYSTEM"})

            storage.write_state(st)

            state_path = Path(td) / "state.json"
            tmp_path = Path(td) / "state.json.tmp"

            self.assertTrue(state_path.exists())
            self.assertFalse(tmp_path.exists())
            self.assertEqual(storage.probe_state(), "OK")

            back = storage.read_state()
            self.assertIsNotNone(back)
            self.assertEqual(back.schema_version, 1)
            self.assertEqual(back.data, st.data)

    def test_read_state_applies_migration_v0_to_v1(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            (Path(td) / "state.json").write_text(
                '{"schema_version": 0, "data": {"boot_count": 7, "clock_mode": "SYSTEM"}}\n',
                encoding="utf-8",
            )

            self.assertEqual(storage.probe_state(), "OK")

            st = storage.read_state()
            self.assertIsNotNone(st)
            self.assertEqual(st.schema_version, 1)
            self.assertEqual(st.data.get("boot_count"), 7)


    def test_probe_state_future_schema_is_incompatible_and_explainable(self):
        with tempfile.TemporaryDirectory() as td:
            storage = FileRuntimeIO(RuntimePaths(root=td))

            (Path(td) / "state.json").write_text(
                "{\"schema_version\": 999, \"data\": {\"boot_count\": 7, \"clock_mode\": \"SYSTEM\"}}\n",
                encoding="utf-8",
            )

            self.assertEqual(storage.probe_state(), "INCOMPATIBLE")
            self.assertIsNone(storage.read_state())
            self.assertEqual(storage.last_state_reject_reason, "FUTURE_SCHEMA")
            self.assertEqual(storage.last_state_observed_schema_version, 999)