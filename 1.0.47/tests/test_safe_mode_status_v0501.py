import json
import tempfile
import unittest
from pathlib import Path

from bootstrap.wiring import build_core_services
from core.status_service import StatusService


class TestSafeModeStatusV0501(unittest.TestCase):
    def test_ok_snapshot_has_safe_mode_normal(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            (runtime_root / "status.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "ts_utc": "2026-02-22T00:00:00+00:00",
                        "status": {"state_artifact_status": "MISSING"},
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )

            services = build_core_services(runtime_root=str(runtime_root))
            ss = StatusService(services)
            res = ss.get_latest_snapshot()

            self.assertEqual(res.reason_code, "OK")
            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertEqual(st.get("safe_mode"), False)
            self.assertEqual(st.get("safe_mode_status"), "NORMAL")
            self.assertEqual(st.get("safe_mode_reasons"), [])
            self.assertEqual(st.get("primary_reason_code"), "OK")
            self.assertEqual(st.get("safe_mode_reason_counts"), {})
            self.assertEqual(st.get("safe_mode_primary_reason"), None)
            sm2 = st.get("safe_mode_v2")
            self.assertTrue(isinstance(sm2, dict))
            self.assertEqual(int(sm2.get("version") or 0), 2)
            self.assertEqual(sm2.get("status"), "NORMAL")
            self.assertEqual(sm2.get("primary_reason"), None)
            self.assertEqual(sm2.get("primary_reason_code"), "OK")
            self.assertTrue(isinstance(sm2.get("signals"), list))
            self.assertEqual(sm2.get("signals"), [])
            ep = sm2.get("enforcement_preview")
            self.assertTrue(isinstance(ep, dict))
            self.assertEqual(bool(ep.get("would_deny_real_arm")), False)
            self.assertEqual(bool(ep.get("would_deny_real_execute")), False)
            
    def test_risk_precheck_violation_triggers_safe_mode_degraded(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            (runtime_root / "status.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "ts_utc": "2026-02-22T00:00:00+00:00",
                        "status": {
                            "state_artifact_status": "MISSING",
                            "risk_precheck": {
                                "version": 1,
                                "ok": False,
                                "violations": [
                                    {
                                        "limit_id": "MAX_MARKET_DATA_STALENESS_SEC",
                                        "reason_code": "RISK_DATA_STALE",
                                        "measured": 10.0,
                                        "threshold": 3.0,
                                        "unit": "sec",
                                    }
                                ],
                            },
                        },
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )

            services = build_core_services(runtime_root=str(runtime_root))
            ss = StatusService(services)
            res = ss.get_latest_snapshot()

            self.assertEqual(res.reason_code, "OK")
            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertEqual(st.get("safe_mode"), True)
            self.assertEqual(st.get("safe_mode_status"), "DEGRADED")
            self.assertTrue(isinstance(st.get("safe_mode_reasons"), list))
            self.assertIn("RISK_DATA_STALE", st.get("safe_mode_reasons"))
            self.assertEqual(st.get("primary_reason_code"), "OK")
            self.assertEqual(st.get("safe_mode_primary_reason"), "RISK_DATA_STALE")
            counts = st.get("safe_mode_reason_counts")
            self.assertTrue(isinstance(counts, dict))
            self.assertEqual(int(counts.get("RISK_DATA_STALE", 0)), 1)
            sm2 = st.get("safe_mode_v2")
            self.assertTrue(isinstance(sm2, dict))
            self.assertEqual(int(sm2.get("version") or 0), 2)
            self.assertEqual(sm2.get("status"), "DEGRADED")
            self.assertEqual(sm2.get("primary_reason"), "RISK_DATA_STALE")
            self.assertEqual(sm2.get("primary_reason_code"), "OK")
            sig = sm2.get("signals")
            self.assertTrue(isinstance(sig, list))
            self.assertTrue(any(isinstance(x, dict) and x.get("code") == "RISK_DATA_STALE" for x in sig))
            ep = sm2.get("enforcement_preview")
            self.assertTrue(isinstance(ep, dict))
            self.assertEqual(bool(ep.get("would_deny_real_arm")), True)
            self.assertEqual(bool(ep.get("would_deny_real_execute")), True)
            
    def test_safe_mode_primary_reason_priority_and_counts(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            (runtime_root / "status.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "ts_utc": "2026-02-22T00:00:00+00:00",
                        "status": {
                            "snapshot_artifact_status": "CORRUPT",
                            "state_artifact_status": "INCOMPATIBLE",
                            "risk_precheck": {
                                "version": 1,
                                "ok": False,
                                "violations": [
                                    {
                                        "limit_id": "MAX_MARKET_DATA_STALENESS_SEC",
                                        "reason_code": "RISK_DATA_STALE",
                                        "measured": 10.0,
                                        "threshold": 3.0,
                                        "unit": "sec",
                                    },
                                    {
                                        "limit_id": "MAX_FEED_LATENCY_MS",
                                        "reason_code": "RISK_FEED_LATENCY_HIGH",
                                        "measured": 2000,
                                        "threshold": 1500,
                                        "unit": "ms",
                                    },
                                    {
                                        "limit_id": "MAX_FEED_LATENCY_MS",
                                        "reason_code": "RISK_FEED_LATENCY_HIGH",
                                        "measured": 2500,
                                        "threshold": 1500,
                                        "unit": "ms",
                                    },
                                ],
                            },
                        },
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )

            services = build_core_services(runtime_root=str(runtime_root))
            ss = StatusService(services)
            res = ss.get_latest_snapshot()

            self.assertEqual(res.reason_code, "OK")
            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertEqual(st.get("safe_mode"), True)
            self.assertEqual(st.get("safe_mode_status"), "DEGRADED")
            self.assertEqual(st.get("primary_reason_code"), "OK")

            # Deterministic primary reason by fixed priority (v0.5.7): snapshot corrupt wins.
            self.assertEqual(st.get("safe_mode_primary_reason"), "SNAPSHOT_CORRUPT")

            # Reasons are stable-order de-duplicated.
            self.assertEqual(
                st.get("safe_mode_reasons"),
                ["SNAPSHOT_CORRUPT", "STATE_INCOMPATIBLE", "RISK_DATA_STALE", "RISK_FEED_LATENCY_HIGH"],
            )

            # Counts are computed from raw signals (before de-dup), so latency appears twice.
            counts = st.get("safe_mode_reason_counts")
            self.assertTrue(isinstance(counts, dict))
            self.assertEqual(int(counts.get("SNAPSHOT_CORRUPT", 0)), 1)
            self.assertEqual(int(counts.get("STATE_INCOMPATIBLE", 0)), 1)
            self.assertEqual(int(counts.get("RISK_DATA_STALE", 0)), 1)
            self.assertEqual(int(counts.get("RISK_FEED_LATENCY_HIGH", 0)), 2)
            sm2 = st.get("safe_mode_v2")
            self.assertTrue(isinstance(sm2, dict))
            self.assertEqual(int(sm2.get("version") or 0), 2)
            self.assertEqual(sm2.get("status"), "DEGRADED")
            # Must match deterministic legacy primary reason.
            self.assertEqual(sm2.get("primary_reason"), "SNAPSHOT_CORRUPT")
            sig = sm2.get("signals")
            self.assertTrue(isinstance(sig, list))
            codes = [x.get("code") for x in sig if isinstance(x, dict)]
            self.assertTrue(set(["SNAPSHOT_CORRUPT", "STATE_INCOMPATIBLE", "RISK_DATA_STALE", "RISK_FEED_LATENCY_HIGH"]).issubset(set(codes)))
            
    def test_risk_precheck_validation_invalid_triggers_safe_mode_degraded(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            (runtime_root / "status.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "ts_utc": "2026-02-22T00:00:00+00:00",
                        "status": {
                            "state_artifact_status": "MISSING",
                            "risk_precheck": {"version": 1, "ok": True, "violations": []},
                            "risk_precheck_validation": {
                                "version": 1,
                                "ok": False,
                                "issues": [
                                    {
                                        "path": "risk_precheck",
                                        "code": "RISK_PRECHECK_OK_WITH_VIOLATIONS",
                                        "message": "ok=true requires empty violations",
                                    }
                                ],
                            },
                        },
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )

            services = build_core_services(runtime_root=str(runtime_root))
            ss = StatusService(services)
            res = ss.get_latest_snapshot()

            self.assertEqual(res.reason_code, "OK")
            self.assertIsNotNone(res.snapshot)
            st = res.snapshot.status

            self.assertEqual(st.get("safe_mode"), True)
            self.assertEqual(st.get("safe_mode_status"), "DEGRADED")
            self.assertTrue(isinstance(st.get("safe_mode_reasons"), list))
            self.assertEqual(st.get("safe_mode_reasons"), ["RISK_PRECHECK_CONTRACT_INVALID"])
            self.assertEqual(st.get("primary_reason_code"), "OK")
            self.assertEqual(st.get("safe_mode_primary_reason"), "RISK_PRECHECK_CONTRACT_INVALID")
            counts = st.get("safe_mode_reason_counts")
            self.assertTrue(isinstance(counts, dict))
            self.assertEqual(int(counts.get("RISK_PRECHECK_CONTRACT_INVALID", 0)), 1)
            sm2 = st.get("safe_mode_v2")
            self.assertTrue(isinstance(sm2, dict))
            self.assertEqual(int(sm2.get("version") or 0), 2)
            self.assertEqual(sm2.get("status"), "DEGRADED")
            self.assertEqual(sm2.get("primary_reason"), "RISK_PRECHECK_CONTRACT_INVALID")
            sig = sm2.get("signals")
            self.assertTrue(isinstance(sig, list))
            self.assertTrue(any(isinstance(x, dict) and x.get("code") == "RISK_PRECHECK_CONTRACT_INVALID" for x in sig))
            
    def test_snapshot_incompatible_has_safe_mode_degraded(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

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

            self.assertEqual(st.get("safe_mode"), True)
            self.assertEqual(st.get("safe_mode_status"), "DEGRADED")
            self.assertTrue(isinstance(st.get("safe_mode_reasons"), list))
            self.assertEqual(st.get("primary_reason_code"), "SNAPSHOT_INCOMPATIBLE")
            # Must keep existing diagnostics.
            self.assertEqual(st.get("safe_mode_primary_reason"), "SNAPSHOT_INCOMPATIBLE")
            counts = st.get("safe_mode_reason_counts")
            self.assertTrue(isinstance(counts, dict))
            self.assertEqual(int(counts.get("SNAPSHOT_INCOMPATIBLE", 0)), 1)
            self.assertEqual(st.get("snapshot_artifact_status"), "INCOMPATIBLE")
            self.assertEqual(st.get("snapshot_reject_reason"), "FUTURE_SCHEMA")