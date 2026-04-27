import json
import tempfile
import unittest
from pathlib import Path

from contracts.events import (
    BootMode,
    Event,
    SystemBootReasonCode,
    SystemCorrelationId,
)
from contracts.runtime import RuntimePaths
from infra.storage.file_runtime_io import FileRuntimeIO
from scripts.build_snapshot import build_snapshot

from core.health.live_consistency_checker import run_live_consistency_check_v1


class TestLiveConsistencyCheckerV0512(unittest.TestCase):
    def test_checker_ok_for_consistent_status(self):
        status = {
            "now_utc": "2026-02-26T00:00:00+00:00",
            "status_payload_version": "v1",
            "risk_precheck": {"version": 1, "ok": True, "violations": []},
            "risk_precheck_validation": {"version": 1, "ok": True, "issues": []},
            "risk_precheck_violation_count": 0,
        }
        out = run_live_consistency_check_v1(status)
        self.assertTrue(isinstance(out, dict))
        self.assertEqual(int(out.get("version", 0)), 1)
        self.assertTrue(out.get("ok") is True)
        self.assertEqual(out.get("issues"), [])

    def test_checker_detects_violation_count_mismatch(self):
        status = {
            "now_utc": "2026-02-26T00:00:00+00:00",
            "status_payload_version": "v1",
            "risk_precheck": {"version": 1, "ok": False, "violations": [{"x": 1}]},
            "risk_precheck_validation": {"version": 1, "ok": True, "issues": []},
            "risk_precheck_violation_count": 0,
        }
        out = run_live_consistency_check_v1(status)
        self.assertFalse(out.get("ok") is True)
        issues = out.get("issues") or []
        codes = {str(x.get("code")) for x in issues if isinstance(x, dict)}
        self.assertIn("RISK_PRECHECK_VIOLATION_COUNT_MISMATCH", codes)

    def test_build_snapshot_writes_live_consistency_check_and_event(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            storage = FileRuntimeIO(RuntimePaths(root=str(runtime_root)))
            storage.append_event(
                Event(
                    ts_utc="2026-02-26T00:00:00+00:00",
                    type="SYSTEM_BOOT",
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_APPEND_ONE.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "boot_mode": BootMode.UNKNOWN.value,
                        "runtime_root_hash": "0123456789abcdef",
                        "ts_boot_utc": "2026-02-26T00:00:00+00:00",
                    },
                )
            )

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            status_path = runtime_root / "status.json"
            self.assertTrue(status_path.exists())
            raw = json.loads(status_path.read_text(encoding="utf-8"))
            status = raw.get("status") or {}
            lcc = status.get("live_consistency_check")
            self.assertTrue(isinstance(lcc, dict))
            self.assertEqual(int(lcc.get("version", 0)), 1)
            self.assertTrue(lcc.get("ok") is True)

            # Gate: new event type must be readable back (no silent canonicalization drop).
            parsed = list(storage.iter_events(limit=50))
            types = [ev.type for ev in parsed]
            self.assertIn("CONSISTENCY_CHECK", types)