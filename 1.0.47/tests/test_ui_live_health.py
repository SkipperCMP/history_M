import tempfile
import unittest
from pathlib import Path

from contracts.events import (
    Event,
    BootMode,
    SystemBootReasonCode,
    SystemCorrelationId,
)
from scripts.build_snapshot import build_snapshot
from scripts.ui_live_health import render_live_health

from contracts.runtime import RuntimePaths
from infra.storage.file_runtime_io import FileRuntimeIO


class TestUiLiveHealth(unittest.TestCase):
    def test_ui_live_health_renders_from_runtime_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            storage = FileRuntimeIO(RuntimePaths(root=str(runtime_root)))
            storage.append_event(
                Event(
                    ts_utc="2026-02-09T00:00:00+00:00",
                    type="SYSTEM_BOOT",
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_APPEND_ONE.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "boot_mode": BootMode.UNKNOWN.value,
                        "runtime_root_hash": "0123456789abcdef",
                        "ts_boot_utc": "2026-02-09T00:00:00+00:00",
                    },
                )
            )
            parsed = list(storage.iter_events(limit=10))
            self.assertEqual(
                len(parsed),
                1,
                "Event was written but rejected by Event.from_dict (reason_code/source/correlation_id/schema/timestamps).",
            )

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            out = render_live_health(str(runtime_root))

            self.assertIn("=== MontrixBot :: Health ===", out)
            self.assertIn("clock_source:", out)
            self.assertIn("now_utc:", out)
            self.assertIn("STATE:", out)
            self.assertIn("boot_count:", out)
            self.assertIn("sim_ticks_seen:", out)
            self.assertIn("replay_hash:", out)
            self.assertIn("time_bucket_kind:", out)
            self.assertIn("time_bucket_start_ts_utc:", out)
            self.assertIn("time_bucket_ticks_seen:", out)
            self.assertIn("obs_window_status:", out)
            self.assertIn("obs_window_ticks_seen:", out)
            # v0.2.7: UI shows human-readable policy reason description via snapshot.status.policy_reason_registry
            self.assertIn("policy_reason_code:", out)
            self.assertIn("policy_reason:", out)
            # build_snapshot evaluates REAL_EXECUTE -> deny-by-default in 0.2.x
            self.assertIn("POLICY_DENY_BY_DEFAULT", out)
            self.assertIn("deny-by-default", out)
