import json
import tempfile
import unittest
from pathlib import Path

from bootstrap.wiring import build_core_services
from core.status_service import StatusService


class TestStatusServiceSnapshotIncompatibleV0413(unittest.TestCase):
    def test_future_snapshot_schema_surfaces_explainable_incompatible_status(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            # Future schema snapshot (incompatible).
            (runtime_root / "status.json").write_text(
                json.dumps(
                    {
                        "schema_version": 999,
                        "ts_utc": "2026-02-22T00:00:00+00:00",
                        "status": {"hello": "world"},
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )

            services = build_core_services(runtime_root=str(runtime_root))
            ss = StatusService(services)
            res = ss.get_latest_snapshot()

            self.assertEqual(res.reason_code, "SNAPSHOT_INCOMPATIBLE")
            self.assertIsNotNone(res.snapshot)

            st = res.snapshot.status
            self.assertIsInstance(st, dict)
            self.assertEqual(st.get("snapshot_artifact_status"), "INCOMPATIBLE")
            self.assertEqual(st.get("snapshot_reject_reason"), "FUTURE_SCHEMA")
            self.assertEqual(st.get("snapshot_observed_schema_version"), 999)
            self.assertEqual(st.get("snapshot_supported_schema_version"), 1)
            self.assertTrue(isinstance(st.get("hint"), str) and st.get("hint"))