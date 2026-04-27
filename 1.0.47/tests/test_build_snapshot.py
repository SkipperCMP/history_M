import shutil
import tempfile
import unittest
from pathlib import Path

import json
import os
from unittest.mock import patch

from contracts.events import (
    Event,
    BootMode,
    EventType,
    SystemBootReasonCode,
    SystemCorrelationId,
    SimTickReasonCode,
    SimTickKind,
    SimSnapshotState,
    SimObservationReasonCode,
)
from bootstrap.wiring import build_core_services
from core.status_service import StatusService
from scripts.build_snapshot import build_snapshot
from contracts.state import CoreState
from contracts.real import validate_risk_precheck_v1


class TestBuildSnapshot(unittest.TestCase):
    def test_build_snapshot_writes_status_and_status_service_returns_ok(self):
        old_env = dict(os.environ)
        try:
            # Ensure deterministic default: SAFE MODE ON -> portfolio is SKIPPED (deny-by-default)
            os.environ.pop("MB_PANIC_STOP", None)
            os.environ.pop("MB_REAL_MODE", None)
            os.environ.pop("MB_REAL_ARMED", None)
            os.environ["MB_REAL_SAFE_MODE"] = "1"

            with tempfile.TemporaryDirectory() as td:
                runtime_root = Path(td)

                # Create one real event via real storage path.
                services = build_core_services(runtime_root=str(runtime_root))
                services.storage.append_event(
                    Event(
                        ts_utc=services.clock.now_utc_iso(),
                        type=EventType.SYSTEM_BOOT.value,
                        reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                        source="SYSTEM",
                        correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "boot_mode": BootMode.UNKNOWN.value,
                            "runtime_root_hash": "0123456789abcdef",
                            "ts_boot_utc": services.clock.now_utc_iso(),
                        },
                    )
                )

                # Gate: anything we write must be readable back (no silent canonicalization drop).
                back_events = list(services.storage.iter_events(limit=200))
                if len(back_events) != 1:
                    rejected = int(getattr(services.storage, "last_iter_rejected_count", 0) or 0)
                    last_reason = getattr(services.storage, "last_iter_last_reject_reason", None)
                    raise AssertionError(
                        f"Expected 1 readable event, got {len(back_events)}. rejected={rejected} last_reason={last_reason}"
                    )

                reason = build_snapshot(str(runtime_root), events_limit=200)
                self.assertEqual(reason, "WROTE_SNAPSHOT")

                self.assertTrue((runtime_root / "status.json").exists())
                # 0.1.x: build_snapshot must also create/update minimal state.json (write-enabled).
                self.assertTrue((runtime_root / "state.json").exists())

                services2 = build_core_services(runtime_root=str(runtime_root))
                st = services2.storage.read_state()
                self.assertIsNotNone(st)
                self.assertGreaterEqual(int(st.data.get("boot_count", 0)), 1)
                self.assertEqual(st.data.get("last_runtime_root_hash"), "0123456789abcdef")

                # Snapshot artifact must be readable via core StatusService.
                svc = StatusService(build_core_services(runtime_root=str(runtime_root)))
                res = svc.get_latest_snapshot()
                self.assertEqual(res.reason_code, "OK")
                self.assertIsNotNone(res.snapshot)
                self.assertEqual(res.snapshot.status.get("events_count"), 1)

                # 0.1.9: policy wiring (read-only) must be present in snapshot.status for UI/diagnostics.
                pld = res.snapshot.status.get("policy_last_decision") or {}
                self.assertEqual(pld.get("decision"), "DENY")
                self.assertEqual(pld.get("reason_code"), "POLICY_DENY_BY_DEFAULT")
                tail = res.snapshot.status.get("policy_trace_tail") or []
                self.assertTrue(isinstance(tail, list))
                self.assertTrue(tail)  # must have at least one trace item

                # 0.7.17: regression guard — REAL safety summary must reflect actual deny (would_block),
                # even if the surfaced decision is WARN for deny-by-default.
                rss = res.snapshot.status.get("real_safety_summary") or {}
                self.assertTrue(isinstance(rss, dict))
                self.assertEqual(int(rss.get("version", 0)), 1)
                self.assertEqual(rss.get("reason_code"), "POLICY_DENY_BY_DEFAULT")
                self.assertEqual(rss.get("decision"), "WARN")
                self.assertEqual(bool(rss.get("would_block")), True)

                # 0.7.18: Operator-boundary preview must surface explicit ALLOW for armed+manual-confirm path.
                op = rss.get("operator_preview") or {}
                self.assertTrue(isinstance(op, dict))
                self.assertEqual(op.get("reason_code"), "POLICY_ALLOW_REAL_ARMED")
                self.assertEqual(op.get("decision"), "ALLOW")
                self.assertEqual(bool(op.get("would_block")), False)

                # 0.7.20: Operator readiness surface must be present (snapshot-only, no execution).
                rog = res.snapshot.status.get("real_operator_gate") or {}
                self.assertTrue(isinstance(rog, dict))
                self.assertEqual(int(rog.get("version", 0)), 1)
                self.assertEqual(int(rog.get("schema_version", 0)), 1)
                self.assertEqual(bool(rog.get("armed")), False)
                self.assertEqual(bool(rog.get("safe_mode")), True)
                self.assertEqual(bool(rog.get("panic_stop")), False)
                self.assertEqual(str(rog.get("real_mode") or ""), "")
                self.assertTrue(rog.get("intent_id") is None)

                c = rog.get("confirm") or {}
                self.assertTrue(isinstance(c, dict))
                self.assertEqual(c.get("status"), "EMPTY")

                self.assertEqual(bool(rog.get("ready")), False)

                s = rog.get("summary")
                self.assertTrue(isinstance(s, str))
                self.assertIn("SAFE_MODE_ON", s)
                self.assertIn("MB_REAL_SAFE_MODE=0", s)
                self.assertIn("NOT_ARMED", s)
                self.assertIn("MB_REAL_ARMED=1", s)
                self.assertIn("REAL_MODE_NOT_CONTROLLED_REAL", s)
                self.assertIn("MB_REAL_MODE=binance_spot", s)

                a = rog.get("actions") or []
                self.assertTrue(isinstance(a, list))
                self.assertEqual(
                    a,
                    [
                        {"code": "SET_ENV", "key": "MB_REAL_SAFE_MODE", "value": "0"},
                        {"code": "SET_ENV", "key": "MB_REAL_ARMED", "value": "1"},
                        {"code": "SET_ENV", "key": "MB_REAL_MODE", "value": "binance_spot"},
                    ],
                )

                # 0.8.35: Recent Activity surface must exist for operator terminal UX (read-only).
                af = res.snapshot.status.get("activity_feed_surface") or {}
                self.assertTrue(isinstance(af, dict))
                self.assertEqual(int(af.get("version", 0)), 1)
                self.assertEqual(str(af.get("status")), "READY")
                self.assertEqual(int(af.get("items_count", 0)), 1)
                items = af.get("items") or []
                self.assertTrue(isinstance(items, list))
                self.assertEqual(len(items), 1)
                first_item = items[0] or {}
                self.assertEqual(first_item.get("event_type"), "SYSTEM_BOOT")
                self.assertEqual(first_item.get("reason_code"), "SYSTEM_BOOT_START")

                # 0.8.36: Signals / Explain surface must exist as a derived read-only narrative layer.
                sx = res.snapshot.status.get("signals_explain_surface") or {}
                self.assertTrue(isinstance(sx, dict))
                self.assertEqual(int(sx.get("version", 0)), 1)
                self.assertEqual(str(sx.get("status")), "READY")
                self.assertEqual(str(sx.get("market_status")), "EMPTY")
                self.assertEqual(str(sx.get("sim_activity")), "IDLE")
                self.assertEqual(int(sx.get("recent_activity_events", 0)), 1)

                # 0.7.27: last execution attempt status must exist (default is NONE in snapshot-only tests).
                rea = res.snapshot.status.get("real_execution_attempt") or {}
                self.assertTrue(isinstance(rea, dict))
                self.assertEqual(int(rea.get("version", 0)), 1)
                self.assertEqual(str(rea.get("status")), "NONE")
                self.assertTrue(rea.get("intent_id") is None)
                self.assertTrue(rea.get("command_id") is None)
                
                b = rog.get("blockers") or []
                self.assertTrue(isinstance(b, list))
                codes = [x.get("code") for x in b if isinstance(x, dict)]
                severities = [x.get("severity") for x in b if isinstance(x, dict)]
                self.assertEqual(
                    codes,
                    ["SAFE_MODE_ON", "NOT_ARMED", "REAL_MODE_NOT_CONTROLLED_REAL"],
                )
                self.assertEqual(
                    severities,
                    ["BLOCK", "BLOCK", "BLOCK"],
                )

                # 0.7.21: REAL_MODE_NOT_CONTROLLED_REAL details must include expected="skeleton|binance_spot".
                rm = None
                for it in b:
                    if isinstance(it, dict) and it.get("code") == "REAL_MODE_NOT_CONTROLLED_REAL":
                        rm = it
                        break
                self.assertTrue(isinstance(rm, dict))
                d = (rm or {}).get("details") or {}
                self.assertTrue(isinstance(d, dict))
                self.assertEqual(d.get("expected"), "skeleton|binance_spot")

                # 0.9.3: REAL risk execution gate must exist as snapshot-only hardening surface.
                rreg = res.snapshot.status.get("real_risk_execution_gate") or {}
                self.assertTrue(isinstance(rreg, dict))
                row = res.snapshot.status.get("real_operator_workflow") or {}
                self.assertTrue(isinstance(row, dict))
                self.assertEqual(int(row.get("version", 0)), 1)
                self.assertEqual(int(row.get("schema_version", 0)), 1)
                self.assertEqual(str(row.get("status")), "WAIT_OPERATOR_GATE")
                self.assertEqual(str(row.get("confirm_status")), "EMPTY")
                self.assertEqual(bool(row.get("operator_gate_ready")), False)
                self.assertEqual(bool(row.get("risk_gate_ready")), False)
                self.assertEqual(str(row.get("execution_status")), "NONE")
                self.assertEqual(row.get("intent_id"), None)
                self.assertEqual(row.get("last_step_type"), "-")
                self.assertEqual(row.get("blockers"), ["SAFE_MODE_ON", "NOT_ARMED", "REAL_MODE_NOT_CONTROLLED_REAL"])
                self.assertEqual(int(rreg.get("version", 0)), 1)
                self.assertEqual(int(rreg.get("schema_version", 0)), 1)
                self.assertEqual(str(rreg.get("status")), "BLOCKED")
                self.assertEqual(bool(rreg.get("ready")), False)
                self.assertEqual(str(rreg.get("risk_reason_code")), "RISK_OK")
                self.assertEqual(bool(rreg.get("operator_gate_ready")), False)
                rb = rreg.get("blockers") or []
                self.assertTrue(isinstance(rb, list))
                rb_codes = [x.get("code") for x in rb if isinstance(x, dict)]
                self.assertIn("OPERATOR_GATE_NOT_READY", rb_codes)
                ra = rreg.get("actions") or []
                self.assertTrue(isinstance(ra, list))
                self.assertIn({"code": "CHECK_OPERATOR_GATE", "blockers": ["SAFE_MODE_ON", "NOT_ARMED", "REAL_MODE_NOT_CONTROLLED_REAL"]}, ra)

                # 0.5.2: Risk limits contract + reason registry must be present for diagnostics (contract-only).
                rl = res.snapshot.status.get("risk_limits_contract") or {}
                self.assertTrue(isinstance(rl, dict))
                self.assertEqual(int(rl.get("version", 0)), 1)
                limits = rl.get("limits") or []
                self.assertTrue(isinstance(limits, list))
                limit_ids = {str(x.get("id")) for x in limits if isinstance(x, dict)}
                self.assertIn("MAX_ORDERS_PER_MINUTE", limit_ids)

                # 0.6.3: real_portfolio must exist in snapshot.status (even if SKIPPED by default)
                realp = res.snapshot.status.get("real_portfolio")
                self.assertTrue(isinstance(realp, dict))
                self.assertEqual(realp.get("status"), "SKIPPED")
                self.assertIn(
                    realp.get("reason"),
                    {"SAFE_MODE_OBSERVABILITY_ONLY", "PANIC_STOP_ACTIVE", "REAL_MODE_DISABLED", "REAL_ARMING_REQUIRED"},
                )
                self.assertIsNone(realp.get("fetched_at_utc"))
                self.assertIsNone(realp.get("fetch_latency_ms"))

                rr = res.snapshot.status.get("risk_reason_registry") or {}
                self.assertTrue(isinstance(rr, dict))
                self.assertEqual(int(rr.get("version", 0)), 1)
                codes = rr.get("codes") or {}
                self.assertTrue(isinstance(codes, dict))
                self.assertIn("RISK_OK", codes)
                self.assertIn("RISK_INTERNAL_UNKNOWN_REASON_CODE", codes)

                # 0.5.3: staleness/latency diagnostics + dry-run risk precheck must exist.
                self.assertTrue(
                    res.snapshot.status.get("data_staleness_sec") is None
                    or isinstance(res.snapshot.status.get("data_staleness_sec"), float)
                )
                self.assertTrue(
                    res.snapshot.status.get("feed_latency_ms") is None
                    or isinstance(res.snapshot.status.get("feed_latency_ms"), int)
                )

                # risk_precheck block (belongs in try, not finally)
                rp = res.snapshot.status.get("risk_precheck") or {}
                self.assertTrue(isinstance(rp, dict))
                rpv = res.snapshot.status.get("risk_precheck_validation") or {}
                self.assertTrue(isinstance(rpv, dict))
                self.assertEqual(int(rpv.get("version", 0)), 1)
                self.assertTrue(isinstance(rpv.get("ok"), bool))
                issues = rpv.get("issues") or []
                self.assertTrue(isinstance(issues, list))
                self.assertEqual(len(issues), 0)
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_time_bucket_1m_counts_session_ticks_in_current_minute(self):
        old_env = dict(os.environ)
        try:
            os.environ["MB_REAL_SAFE_MODE"] = "1"
            os.environ["MB_PANIC_STOP"] = "0"
            os.environ.pop("MB_REAL_MODE", None)
            os.environ.pop("MB_REAL_ARMED", None)

            with tempfile.TemporaryDirectory() as td:
                runtime_root = Path(td)
                services = build_core_services(runtime_root=str(runtime_root))

                services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

                services.storage.append_event(
                    Event(
                        ts_utc="2026-02-14T00:00:00+00:00",
                        type=EventType.SYSTEM_BOOT.value,
                        reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                        source="SYSTEM",
                        correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "boot_mode": BootMode.UNKNOWN.value,
                            "runtime_root_hash": "0123456789abcdef",
                            "ts_boot_utc": "2026-02-14T00:00:00+00:00",
                        },
                    )
                )

                # Two session ticks in the same minute (00:01:xx). FIXED mode uses last event ts_utc as now_utc.
                services.storage.append_event(
                    Event(
                        ts_utc="2026-02-14T00:01:10+00:00",
                        type=EventType.SIM_TICK.value,
                        reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                        source="SIM",
                        correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "tick_source": "SIM",
                            "tick_kind": SimTickKind.TIMER.value,
                            "snapshot_state": SimSnapshotState.OK.value,
                            "events_seen": 1,
                            "ts_tick_utc": "2026-02-14T00:01:10+00:00",
                        },
                    )
                )
                services.storage.append_event(
                    Event(
                        ts_utc="2026-02-14T00:01:50+00:00",
                        type=EventType.SIM_TICK.value,
                        reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                        source="SIM",
                        correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "tick_source": "SIM",
                            "tick_kind": SimTickKind.TIMER.value,
                            "snapshot_state": SimSnapshotState.OK.value,
                            "events_seen": 2,
                            "ts_tick_utc": "2026-02-14T00:01:50+00:00",
                        },
                    )
                )

                reason = build_snapshot(str(runtime_root), events_limit=200)
                self.assertEqual(reason, "WROTE_SNAPSHOT")

                snap = services.storage.read_snapshot()
                self.assertIsNotNone(snap)
                st_snap = (snap.status or {})
                self.assertEqual(st_snap.get("runtime_mode"), "SIM")
                self.assertEqual(st_snap.get("execution_mode"), "SAFE")
                mc = st_snap.get("mode_consistency") or {}
                self.assertTrue(isinstance(mc, dict))
                self.assertEqual(mc.get("version"), 1)
                self.assertEqual(mc.get("decision"), "OK")
                self.assertEqual(mc.get("reasons"), [])
                self.assertEqual(mc.get("reason_priority_version"), 1)
                self.assertIsNone(mc.get("top_priority"))
                self.assertEqual(mc.get("top_priority_source"), "build_snapshot.priority_map")
                self.assertIsNone(mc.get("top_reason"))
                
                inv = mc.get("reason_priority_inventory") or []
                self.assertTrue(isinstance(inv, list))
                self.assertEqual(mc.get("reason_priority_inventory_version"), 1)
                prios = [int(x.get("priority")) for x in inv if isinstance(x, dict)]
                self.assertEqual(prios, sorted(prios))

                gd = st_snap.get("gap_diagnostics") or {}
                self.assertTrue(isinstance(gd, dict))
                self.assertEqual(gd.get("version"), 1)
                self.assertEqual(gd.get("risk_hint"), "OK")
                self.assertEqual(gd.get("has_open_orders"), False)
                self.assertEqual(gd.get("tp_orders"), 0)
                self.assertEqual(gd.get("sl_orders"), 0)
                self.assertEqual(gd.get("source"), "NOT_IMPLEMENTED")
                self.assertTrue(isinstance(gd.get("reasons"), list))

                sp = st_snap.get("staleness_protection") or {}
                self.assertTrue(isinstance(sp, dict))
                self.assertEqual(sp.get("version"), 1)
                self.assertIn(str(sp.get("decision") or ""), {"OK", "WARN", "HARD"})
                thr = sp.get("threshold_sec") or {}
                self.assertTrue(isinstance(thr, dict))
                self.assertTrue(isinstance(sp.get("reason_codes"), list))
                
                self.assertIn("market_data_staleness_sec", st_snap)
                self.assertIn("market_feed_latency_ms", st_snap)
                self.assertEqual(st_snap.get("market_last_tick_ts_utc"), "2026-02-14T00:01:50+00:00")
                summ = st_snap.get("market_latency_summary")
                self.assertTrue(isinstance(summ, dict))
                self.assertEqual(summ.get("version"), 1)
                self.assertEqual(summ.get("decision"), "OK")
                self.assertEqual(summ.get("reason_code"), "OK")
                self.assertEqual(summ.get("violations"), [])
                self.assertEqual(summ.get("violations_echo"), [])
                measured = summ.get("measured") or {}
                self.assertTrue(isinstance(measured, dict))
                self.assertEqual(measured.get("source"), "market")
                self.assertEqual(measured.get("measured_at_ts_utc"), "2026-02-14T00:01:50+00:00")
                thr = summ.get("threshold") or {}
                self.assertTrue(isinstance(thr, dict))
                self.assertTrue(isinstance(thr.get("hard"), dict))
                self.assertTrue(isinstance(thr.get("warn"), dict))
                self.assertEqual(thr.get("hard").get("market_data_staleness_sec"), 3.0)
                self.assertEqual(thr.get("hard").get("market_feed_latency_ms"), 1500)
                self.assertIsNone(thr.get("warn").get("market_data_staleness_sec"))
                self.assertIsNone(thr.get("warn").get("market_feed_latency_ms"))

                tsrc = summ.get("threshold_source") or {}
                self.assertTrue(isinstance(tsrc, dict))
                self.assertEqual(tsrc.get("market_data_staleness_sec"), "RISK_LIMITS_CONTRACT_V1:MAX_MARKET_DATA_STALENESS_SEC.default")
                self.assertEqual(tsrc.get("market_feed_latency_ms"), "RISK_LIMITS_CONTRACT_V1:MAX_FEED_LATENCY_MS.default")
                services2 = build_core_services(runtime_root=str(runtime_root))
                st = services2.storage.read_state()
                self.assertIsNotNone(st)

                self.assertEqual(st.data.get("time_bucket_kind"), "1m")
                self.assertEqual(st.data.get("time_bucket_start_ts_utc"), "2026-02-14T00:01:00+00:00")
                self.assertEqual(int(st.data.get("time_bucket_ticks_seen", -1)), 2)
        finally:
            os.environ.clear()
            os.environ.update(old_env)


    def test_real_risk_execution_gate_surfaces_risk_violations(self):
        old_env = dict(os.environ)
        try:
            os.environ["MB_REAL_SAFE_MODE"] = "0"
            os.environ["MB_REAL_MODE"] = "skeleton"
            os.environ["MB_REAL_ARMED"] = "1"
            os.environ.pop("MB_PANIC_STOP", None)

            with tempfile.TemporaryDirectory() as td:
                runtime_root = Path(td)
                services = build_core_services(runtime_root=str(runtime_root))
                services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

                services.storage.append_event(
                    Event(
                        ts_utc="2026-03-20T00:00:00+00:00",
                        type=EventType.SYSTEM_BOOT.value,
                        reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                        source="SYSTEM",
                        correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "boot_mode": BootMode.UNKNOWN.value,
                            "runtime_root_hash": "0123456789abcdef",
                            "ts_boot_utc": "2026-03-20T00:00:00+00:00",
                        },
                    )
                )

                services.storage.append_event(
                    Event(
                        ts_utc="2026-03-20T00:00:10+00:00",
                        type=EventType.SIM_TICK.value,
                        reason_code=SimTickReasonCode.SIM_TICK_EXTERNAL.value,
                        source="SIM",
                        correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "tick_source": "SIM",
                            "tick_kind": SimTickKind.EXTERNAL.value,
                            "snapshot_state": SimSnapshotState.OK.value,
                            "events_seen": 1,
                            "ts_tick_utc": "2026-03-20T00:00:10+00:00",
                        },
                    )
                )

                services.storage.append_event(
                    Event(
                        ts_utc="2026-03-20T00:30:20+00:00",
                        type=EventType.SIM_OBSERVATION.value,
                        reason_code=SimObservationReasonCode.SIM_OBSERVATION_OK.value,
                        source="SIM",
                        correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "snapshot_state": SimSnapshotState.OK.value,
                            "events_seen": 2,
                            "ts_observed_utc": "2026-03-20T00:30:20+00:00",
                        },
                    )
                )

                reason = build_snapshot(str(runtime_root), events_limit=200)
                self.assertEqual(reason, "WROTE_SNAPSHOT")

                snap = services.storage.read_snapshot()
                self.assertIsNotNone(snap)
                rreg = (snap.status if snap is not None else {}).get("real_risk_execution_gate") or {}
                self.assertEqual(str(rreg.get("status")), "BLOCKED")
                self.assertEqual(str(rreg.get("risk_reason_code")), "RISK_DATA_STALE")
                blockers = rreg.get("blockers") or []
                codes = [x.get("code") for x in blockers if isinstance(x, dict)]
                self.assertIn("RISK_DATA_STALE", codes)
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_market_latency_summary_consistent_with_risk_precheck_violations(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            # FIXED mode uses last event ts_utc as now_utc.
            services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

            # Market tick is old, but we advance now_utc by writing a later non-tick event.
            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:00+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 1,
                        "ts_tick_utc": "2026-02-14T00:00:00+00:00",
                    },
                )
            )

            services.storage.append_event(
                Event(
                    # Advance now_utc far enough to exceed any reasonable staleness threshold.
                    ts_utc="2026-02-14T00:30:00+00:00",
                    type=EventType.SIM_OBSERVATION.value,
                    reason_code=SimObservationReasonCode.SIM_OBSERVATION_OK.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    why_not=None,
                    payload={"payload_version": 1},
                )
            )

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            snap = services.storage.read_snapshot()
            self.assertIsNotNone(snap)
            st_snap = (snap.status or {})

            # risk_precheck is the source-of-truth for violations; summary must agree (in both empty/non-empty cases).
            rp = st_snap.get("risk_precheck") or {}
            self.assertTrue(isinstance(rp, dict))
            rp_violations = rp.get("violations") or []
            self.assertTrue(isinstance(rp_violations, list))

            rp_sev = str(rp.get("severity") or "OK")
            self.assertIn(rp_sev, {"OK", "WARN", "HARD"})

            summ = st_snap.get("market_latency_summary")
            self.assertTrue(isinstance(summ, dict))
            self.assertEqual(summ.get("version"), 1)

            # Summary is derived: decision must match risk_precheck severity.
            self.assertEqual(str(summ.get("decision") or ""), rp_sev)

            sp = st_snap.get("staleness_protection") or {}
            self.assertTrue(isinstance(sp, dict))
            self.assertEqual(sp.get("version"), 1)

            # If risk_precheck contains data-staleness violation, staleness_protection must flag HARD (diagnostics-only).
            has_stale = any(
                isinstance(v, dict)
                and v.get("limit_id") == "MAX_MARKET_DATA_STALENESS_SEC"
                and v.get("reason_code") == "RISK_DATA_STALE"
                for v in rp_violations
            )
            if has_stale:
                self.assertEqual(str(sp.get("decision") or ""), "HARD")
                self.assertIn("RISK_DATA_STALE", (sp.get("reason_codes") or []))
                
            sviol = summ.get("violations") or []
            self.assertTrue(isinstance(sviol, list))
            echo = summ.get("violations_echo") or []
            self.assertTrue(isinstance(echo, list))
            self.assertEqual(echo, rp_violations)

            if len(rp_violations) == 0:
                # If precheck has no violations, summary must have none.
                self.assertEqual(rp_sev, "OK")
                self.assertEqual(sviol, [])
            else:
                # If precheck has violations, summary must have at least one and cover the same reason codes.
                self.assertTrue(len(sviol) >= 1)
                rp_codes = {str(v.get("reason_code") or "") for v in rp_violations if isinstance(v, dict)}
                s_codes = {str(v.get("code") or "") for v in sviol if isinstance(v, dict)}
                self.assertTrue(len(rp_codes) >= 1)
                self.assertTrue(rp_codes.issubset(s_codes))

    def test_mode_consistency_warn_when_safe_and_armed_flags_set(self):
        old_env = dict(os.environ)
        try:
            # conflict: SAFE forced + ARMED flag simultaneously
            os.environ["MB_REAL_SAFE_MODE"] = "1"
            os.environ["MB_REAL_ARMED"] = "1"
            # keep SIM runtime (no MB_REAL_MODE)
            os.environ.pop("MB_REAL_MODE", None)
            os.environ.pop("MB_PANIC_STOP", None)

            with tempfile.TemporaryDirectory() as td:
                runtime_root = Path(td)
                services = build_core_services(runtime_root=str(runtime_root))
                services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

                services.storage.append_event(
                    Event(
                        ts_utc="2026-02-14T00:00:00+00:00",
                        type=EventType.SIM_TICK.value,
                        reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                        source="SIM",
                        correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "tick_source": "SIM",
                            "tick_kind": SimTickKind.TIMER.value,
                            "snapshot_state": SimSnapshotState.OK.value,
                            "events_seen": 1,
                            "ts_tick_utc": "2026-02-14T00:00:00+00:00",
                        },
                    )
                )

                reason = build_snapshot(str(runtime_root), events_limit=200)
                self.assertEqual(reason, "WROTE_SNAPSHOT")

                snap = services.storage.read_snapshot()
                self.assertIsNotNone(snap)
                st_snap = (snap.status or {})

                mc = st_snap.get("mode_consistency") or {}
                self.assertTrue(isinstance(mc, dict))
                self.assertEqual(mc.get("version"), 1)
                self.assertEqual(mc.get("decision"), "WARN")
                reasons = mc.get("reasons") or []
                self.assertTrue(isinstance(reasons, list))
                codes = {str(x.get("code") or "") for x in reasons if isinstance(x, dict)}
                self.assertIn("MODE_SAFE_AND_ARMED_FLAGS_SET", codes)
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_mode_consistency_warn_when_panic_stop_active(self):
        old_env = dict(os.environ)
        try:
            os.environ["MB_PANIC_STOP"] = "1"
            os.environ.pop("MB_REAL_MODE", None)
            os.environ.pop("MB_REAL_SAFE_MODE", None)
            os.environ.pop("MB_REAL_ARMED", None)

            with tempfile.TemporaryDirectory() as td:
                runtime_root = Path(td)
                services = build_core_services(runtime_root=str(runtime_root))
                services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

                services.storage.append_event(
                    Event(
                        ts_utc="2026-02-14T00:00:00+00:00",
                        type=EventType.SIM_TICK.value,
                        reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                        source="SIM",
                        correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "tick_source": "SIM",
                            "tick_kind": SimTickKind.TIMER.value,
                            "snapshot_state": SimSnapshotState.OK.value,
                            "events_seen": 1,
                            "ts_tick_utc": "2026-02-14T00:00:00+00:00",
                        },
                    )
                )

                reason = build_snapshot(str(runtime_root), events_limit=200)
                self.assertEqual(reason, "WROTE_SNAPSHOT")

                snap = services.storage.read_snapshot()
                self.assertIsNotNone(snap)
                st_snap = (snap.status or {})

                mc = st_snap.get("mode_consistency") or {}
                self.assertTrue(isinstance(mc, dict))
                self.assertEqual(mc.get("version"), 1)
                self.assertEqual(mc.get("decision"), "WARN")
                self.assertEqual(mc.get("reason_priority_version"), 1)
                self.assertEqual(mc.get("top_priority"), 0)
                tr = mc.get("top_reason")
                self.assertTrue(isinstance(tr, dict))
                self.assertEqual(tr.get("code"), "MODE_PANIC_STOP_ACTIVE")
                self.assertEqual(tr.get("priority"), 0)
                self.assertTrue(isinstance(tr.get("detail"), str))

                inv = mc.get("reason_priority_inventory") or []
                self.assertTrue(isinstance(inv, list))
                self.assertEqual(mc.get("reason_priority_inventory_version"), 1)
                inv_map = {str(x.get("code") or ""): int(x.get("priority")) for x in inv if isinstance(x, dict)}
                self.assertEqual(inv_map.get("MODE_PANIC_STOP_ACTIVE"), 0)

                reasons = mc.get("reasons") or []
                self.assertTrue(isinstance(reasons, list))
                for r in reasons:
                    self.assertTrue(isinstance(r, dict))
                    self.assertTrue(isinstance(r.get("code"), str))
                    self.assertTrue(bool(r.get("code")))
                    self.assertTrue(isinstance(r.get("detail"), str))
                codes = {str(x.get("code") or "") for x in reasons if isinstance(x, dict)}
                self.assertIn("MODE_PANIC_STOP_ACTIVE", codes)
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_mode_consistency_top_reason_is_panic_when_multiple_reasons(self):
        old_env = dict(os.environ)
        try:
            # multiple reasons: PANIC + SAFE/ARMED conflict + SIM+ARMED
            os.environ["MB_PANIC_STOP"] = "1"
            os.environ["MB_REAL_SAFE_MODE"] = "1"
            os.environ["MB_REAL_ARMED"] = "1"
            os.environ.pop("MB_REAL_MODE", None)

            with tempfile.TemporaryDirectory() as td:
                runtime_root = Path(td)
                services = build_core_services(runtime_root=str(runtime_root))
                services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

                services.storage.append_event(
                    Event(
                        ts_utc="2026-02-14T00:00:00+00:00",
                        type=EventType.SIM_TICK.value,
                        reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                        source="SIM",
                        correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                        why_not=None,
                        payload={
                            "payload_version": 1,
                            "tick_source": "SIM",
                            "tick_kind": SimTickKind.TIMER.value,
                            "snapshot_state": SimSnapshotState.OK.value,
                            "events_seen": 1,
                            "ts_tick_utc": "2026-02-14T00:00:00+00:00",
                        },
                    )
                )

                reason = build_snapshot(str(runtime_root), events_limit=200)
                self.assertEqual(reason, "WROTE_SNAPSHOT")

                snap = services.storage.read_snapshot()
                self.assertIsNotNone(snap)
                st_snap = (snap.status or {})

                mc = st_snap.get("mode_consistency") or {}
                self.assertTrue(isinstance(mc, dict))
                self.assertEqual(mc.get("version"), 1)
                self.assertEqual(mc.get("decision"), "WARN")
                reasons = mc.get("reasons") or []
                self.assertTrue(isinstance(reasons, list))
                self.assertTrue(len(reasons) >= 1)
                self.assertTrue(isinstance(reasons[0], dict))
                self.assertEqual(str(reasons[0].get("code") or ""), "MODE_PANIC_STOP_ACTIVE")

                tr = mc.get("top_reason")
                self.assertTrue(isinstance(tr, dict))
                self.assertEqual(tr.get("code"), "MODE_PANIC_STOP_ACTIVE")
                self.assertEqual(tr.get("priority"), 0)
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_build_snapshot_emits_system_boot_when_missing(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            services = build_core_services(runtime_root=str(runtime_root))
            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(any(e.type == EventType.SYSTEM_BOOT.value for e in events))

    def test_observation_window_is_scoped_from_last_system_boot(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            services = build_core_services(runtime_root=str(runtime_root))

            # Tick BEFORE boot (must not be counted in session-scoped window).
            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:01+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 1,
                        "ts_tick_utc": "2026-02-14T00:00:01+00:00",
                    },
                )
            )

            # Boot event.
            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:02+00:00",
                    type=EventType.SYSTEM_BOOT.value,
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "boot_mode": BootMode.UNKNOWN.value,
                        "runtime_root_hash": "0123456789abcdef",
                        "ts_boot_utc": "2026-02-14T00:00:02+00:00",
                    },
                )
            )

            # Ticks AFTER boot (must be counted).
            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:03+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 3,
                        "ts_tick_utc": "2026-02-14T00:00:03+00:00",
                    },
                )
            )
            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:04+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 4,
                        "ts_tick_utc": "2026-02-14T00:00:04+00:00",
                    },
                )
            )

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            services2 = build_core_services(runtime_root=str(runtime_root))
            st = services2.storage.read_state()
            self.assertIsNotNone(st)

            # sim_ticks_seen counts all ticks in replay window.
            self.assertEqual(int(st.data.get("sim_ticks_seen", -1)), 3)

            # obs window counts only ticks after last SYSTEM_BOOT.
            self.assertEqual(st.data.get("obs_window_status"), "OPEN")
            self.assertEqual(int(st.data.get("obs_window_ticks_seen", -1)), 2)
            self.assertEqual(st.data.get("obs_window_opened_ts_utc"), "2026-02-14T00:00:03+00:00")
            self.assertEqual(st.data.get("obs_window_last_tick_ts_utc"), "2026-02-14T00:00:04+00:00")

    def test_clock_mode_fixed_uses_last_event_ts_as_now_utc(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:02+00:00",
                    type=EventType.SYSTEM_BOOT.value,
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "boot_mode": BootMode.UNKNOWN.value,
                        "runtime_root_hash": "0123456789abcdef",
                        "ts_boot_utc": "2026-02-14T00:00:02+00:00",
                    },
                )
            )

            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:03+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 1,
                        "ts_tick_utc": "2026-02-14T00:00:03+00:00",
                    },
                )
            )

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            snap = services.storage.read_snapshot()
            self.assertIsNotNone(snap)
            self.assertEqual(snap.ts_utc, "2026-02-14T00:00:03+00:00")
            self.assertEqual((snap.status or {}).get("now_utc"), "2026-02-14T00:00:03+00:00")
            self.assertEqual((snap.status or {}).get("now_source"), "FIXED_LAST_EVENT")

    def test_clock_mode_sim_uses_last_sim_tick_payload_ts_as_now_utc(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "SIM"}))

            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:02+00:00",
                    type=EventType.SYSTEM_BOOT.value,
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "boot_mode": BootMode.UNKNOWN.value,
                        "runtime_root_hash": "0123456789abcdef",
                        "ts_boot_utc": "2026-02-14T00:00:02+00:00",
                    },
                )
            )

            # ts_utc differs from payload ts_tick_utc: SIM mode must prefer payload ts_tick_utc.
            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:04+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 1,
                        "ts_tick_utc": "2026-02-14T00:00:05+00:00",
                    },
                )
            )

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            snap = services.storage.read_snapshot()
            self.assertIsNotNone(snap)
            self.assertEqual(snap.ts_utc, "2026-02-14T00:00:05+00:00")
            self.assertEqual((snap.status or {}).get("now_utc"), "2026-02-14T00:00:05+00:00")
            self.assertEqual((snap.status or {}).get("now_source"), "SIM_LAST_TICK")

    def test_replay_hash_is_stable_for_same_eventlog(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)
            services = build_core_services(runtime_root=str(runtime_root))

            services.storage.write_state(CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "FIXED"}))

            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:00:00+00:00",
                    type=EventType.SYSTEM_BOOT.value,
                    reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                    source="SYSTEM",
                    correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "boot_mode": BootMode.UNKNOWN.value,
                        "runtime_root_hash": "0123456789abcdef",
                        "ts_boot_utc": "2026-02-14T00:00:00+00:00",
                    },
                )
            )

            services.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:01:10+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 1,
                        "ts_tick_utc": "2026-02-14T00:01:10+00:00",
                    },
                )
            )

            self.assertEqual(build_snapshot(str(runtime_root), events_limit=200), "WROTE_SNAPSHOT")
            st1 = build_core_services(runtime_root=str(runtime_root)).storage.read_state()
            self.assertIsNotNone(st1)
            h1 = st1.data.get("replay_hash")
            self.assertTrue(isinstance(h1, str) and len(h1) == 64)

            # Second build with same eventlog: boot_count changes, but replay_hash must not.
            self.assertEqual(build_snapshot(str(runtime_root), events_limit=200), "WROTE_SNAPSHOT")
            st2 = build_core_services(runtime_root=str(runtime_root)).storage.read_state()
            self.assertIsNotNone(st2)
            h2 = st2.data.get("replay_hash")
            self.assertEqual(h1, h2)

            # Change eventlog: append tick => replay_hash must change.
            services2 = build_core_services(runtime_root=str(runtime_root))
            services2.storage.append_event(
                Event(
                    ts_utc="2026-02-14T00:01:20+00:00",
                    type=EventType.SIM_TICK.value,
                    reason_code=SimTickReasonCode.SIM_TICK_TIMER.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "tick_source": "SIM",
                        "tick_kind": SimTickKind.TIMER.value,
                        "snapshot_state": SimSnapshotState.OK.value,
                        "events_seen": 2,
                        "ts_tick_utc": "2026-02-14T00:01:20+00:00",
                    },
                )
            )

            self.assertEqual(build_snapshot(str(runtime_root), events_limit=200), "WROTE_SNAPSHOT")
            st3 = build_core_services(runtime_root=str(runtime_root)).storage.read_state()
            self.assertIsNotNone(st3)
            h3 = st3.data.get("replay_hash")
            self.assertNotEqual(h1, h3)

    def test_build_snapshot_nonempty_events_but_all_invalid_still_writes_snapshot_due_to_system_boot(self):
        with tempfile.TemporaryDirectory() as td:
            runtime_root = Path(td)

            # Write a non-empty events.jsonl with an invalid event dict (bad type).
            bad_line = json.dumps(
                {
                    "schema_version": 1,
                    "ts_utc": "2026-02-05T00:00:00+00:00",
                    "type": "NOT_A_REAL_TYPE",
                    "reason_code": "X",
                    "source": "SYSTEM",
                    "correlation_id": "CID_SMOKE_FULL_CYCLE",
                    "why_not": None,
                    "payload": {},
                }
            )
            (runtime_root / "events.jsonl").write_text(bad_line + "\n", encoding="utf-8")

            reason = build_snapshot(str(runtime_root), events_limit=200)
            self.assertEqual(reason, "WROTE_SNAPSHOT")

            services = build_core_services(runtime_root=str(runtime_root))
            events = list(services.storage.iter_events(limit=50))
            self.assertTrue(any(e.type == EventType.SYSTEM_BOOT.value for e in events))


    def test_real_operator_workflow_requires_execute_permit_after_confirm(self):
        old_env = dict(os.environ)
        try:
            os.environ["MB_PANIC_STOP"] = "0"
            os.environ["MB_REAL_SAFE_MODE"] = "0"
            os.environ["MB_REAL_ARMED"] = "1"
            os.environ["MB_REAL_MODE"] = "skeleton"

            with tempfile.TemporaryDirectory() as td:
                runtime_root = Path(td)
                services = build_core_services(runtime_root=str(runtime_root))

                intent_id = "intent_real_confirmed"
                (runtime_root / "confirm").mkdir(parents=True, exist_ok=True)
                (runtime_root / "confirm" / f"{intent_id}.json").write_text(
                    json.dumps({"intent_id": intent_id, "actor": "human", "ts_utc": "2026-03-24T00:00:01+00:00"}) + "\n",
                    encoding="utf-8",
                )

                services.storage.append_event(
                    Event(
                        ts_utc="2026-03-24T00:00:00+00:00",
                        type=EventType.REAL_INTENT_CREATED.value,
                        reason_code="OK",
                        source="REAL",
                        correlation_id="CID_EXEC_PERMIT",
                        payload={
                            "intent_id": intent_id,
                            "strategy_id": "rocket_2_anchors",
                            "action": "OPEN",
                            "params": {"symbol": "BTCUSDT", "qty": 0.001},
                        },
                    )
                )
                services.storage.append_event(
                    Event(
                        ts_utc="2026-03-24T00:00:00+00:00",
                        type=EventType.REAL_INTENT_CONFIRMED.value,
                        reason_code="READY",
                        source="REAL",
                        correlation_id="CID_EXEC_PERMIT",
                        payload={
                            "intent_id": intent_id,
                            "strategy_id": "rocket_2_anchors",
                            "manual_confirm_source": "token_file",
                            "manual_confirm_details": {"path": str(runtime_root / "confirm" / f"{intent_id}.json")},
                        },
                    )
                )

                reason = build_snapshot(str(runtime_root), events_limit=200)
                self.assertEqual(reason, "WROTE_SNAPSHOT")

                snap = json.loads((runtime_root / "status.json").read_text(encoding="utf-8"))
                row = snap.get("status", {}).get("real_operator_workflow") or {}
                self.assertEqual(row.get("status"), "WAIT_EXECUTE_PERMIT")
                self.assertEqual(row.get("confirm_status"), "READY")
                self.assertEqual(row.get("execution_permit_status"), "NEED_EXECUTE_PERMIT")
                self.assertEqual(row.get("blockers"), ["EXECUTE_PERMIT_MISSING"])
                self.assertIn("execution-permit artifact", str(row.get("next_action")))
        finally:
            os.environ.clear()
            os.environ.update(old_env)
 

    def test_build_core_services_does_not_autoload_local_dotenv(self):
        old_env = dict(os.environ)
        old_cwd = os.getcwd()
        project_root = Path(tempfile.mkdtemp())
        try:
            Path(project_root / ".env").write_text(
                "MB_REAL_SAFE_MODE=0\n"
                "MB_REAL_ARMED=1\n"
                "MB_REAL_MODE=binance_spot\n",
                encoding="utf-8",
            )
            os.chdir(project_root)

            for key in [
                "MB_REAL_SAFE_MODE",
                "MB_REAL_ARMED",
                "MB_REAL_MODE",
            ]:
                os.environ.pop(key, None)

            build_core_services(runtime_root=str(project_root / "runtime"))

            self.assertIsNone(os.environ.get("MB_REAL_SAFE_MODE"))
            self.assertIsNone(os.environ.get("MB_REAL_ARMED"))
            self.assertIsNone(os.environ.get("MB_REAL_MODE"))
        finally:
            os.chdir(old_cwd)
            shutil.rmtree(project_root, ignore_errors=True)
            os.environ.clear()
            os.environ.update(old_env)


    def test_build_snapshot_real_portfolio_uses_local_dotenv_file(self):
        old_env = dict(os.environ)
        old_cwd = os.getcwd()
        project_root = Path(tempfile.mkdtemp())
        try:
            runtime_root = project_root / "runtime"
            Path(project_root / ".env").write_text(
                "MB_PANIC_STOP=0\n"
                "MB_REAL_SAFE_MODE=0\n"
                "MB_REAL_ARMED=1\n"
                "MB_REAL_MODE=binance_spot\n"
                "MB_BINANCE_API_KEY=dotenv_key\n"
                "MB_BINANCE_API_SECRET=dotenv_secret\n",
                encoding="utf-8",
            )
            os.chdir(project_root)

            for key in [
                "MB_PANIC_STOP",
                "MB_REAL_SAFE_MODE",
                "MB_REAL_ARMED",
                "MB_REAL_MODE",
                "MB_BINANCE_API_KEY",
                "MB_BINANCE_API_SECRET",
            ]:
                os.environ.pop(key, None)

            class _Adapter:
                def __init__(self, *args, **kwargs):
                    pass

                def get_balances(self):
                    return [
                        {"asset": "USDT", "free": "1234", "locked": "0"},
                        {"asset": "BNB", "free": "1.2", "locked": "0"},
                        {"asset": "BTC", "free": "0.01", "locked": "0"},
                    ]

                def get_ticker_price(self, symbol: str):
                    if symbol == "BNBUSDT":
                        return "300"
                    if symbol == "BTCUSDT":
                        return "50000"
                    raise RuntimeError("unexpected symbol")

            with patch("scripts.build_snapshot.BinanceSpotAdapter", _Adapter):
                reason = build_snapshot(str(runtime_root), events_limit=200, load_local_env=True)

            self.assertEqual(reason, "WROTE_SNAPSHOT")

            snap = json.loads((runtime_root / "status.json").read_text(encoding="utf-8"))
            realp = snap.get("status", {}).get("real_portfolio") or {}
            self.assertEqual(realp.get("status"), "OK")
            self.assertEqual(realp.get("source"), "binance_spot")
            self.assertEqual(
                realp.get("balances"),
                [
                    {"asset": "BNB", "free": "1.2", "locked": "0", "usd_value": 360.0},
                    {"asset": "BTC", "free": "0.01", "locked": "0", "usd_value": 500.0},
                    {"asset": "USDT", "free": "1234", "locked": "0", "usd_value": 1234.0},
                ],
            )
            self.assertEqual(realp.get("portfolio_total_usd_raw"), 2094.0)
            self.assertEqual(realp.get("portfolio_total_usd_display"), 2094.0)
            self.assertTrue(isinstance(realp.get("fetched_at_utc"), str))
            self.assertTrue(bool(realp.get("fetched_at_utc")))
            self.assertTrue(isinstance(realp.get("fetch_latency_ms"), int))
            self.assertGreaterEqual(realp.get("fetch_latency_ms"), 0)
        finally:
            os.chdir(old_cwd)
            shutil.rmtree(project_root, ignore_errors=True)
            os.environ.clear()
            os.environ.update(old_env)
            

    def test_risk_precheck_validator_flags_inconsistent_payload(self):
        bad = {
            "version": 1,
            "ok": True,
            "violations": [
                {
                    "limit_id": "MAX_MARKET_DATA_STALENESS_SEC",
                    "reason_code": "RISK_DATA_STALE",
                    "measured": 10.0,
                    "threshold": 3.0,
                    "unit": "sec",
                }
            ],
        }
        issues = validate_risk_precheck_v1(bad)
        self.assertTrue(isinstance(issues, list))
        self.assertTrue(any(isinstance(x, dict) and x.get("code") == "RISK_PRECHECK_OK_WITH_VIOLATIONS" for x in issues))