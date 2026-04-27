from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from contracts.events import Event, EventType
from contracts.snapshots import CoreSnapshot
from contracts.state import CoreState, StateArtifactStatus
from contracts.ui_navigation import build_operator_navigation_hint
from core.health.real_final_acceptance import build_real_final_acceptance_surface
from core.services import CoreServices


@dataclass(frozen=True)
class StatusResult:
    snapshot: Optional[CoreSnapshot]
    reason_code: str


@dataclass(frozen=True)
class EventsResult:
    events: list[Event]
    reason_code: str


class StatusService:
    """
    Read-only facade for UI/diagnostics.

    This is the canonical way to read current snapshot/events from Storage.
    """

    def __init__(self, services: CoreServices) -> None:
        self._services = services

    def get_latest_snapshot(self) -> StatusResult:
        def _clock_source() -> str:
            c = self._services.clock
            return f"{c.__class__.__module__}.{c.__class__.__name__}"

        def _with_time(status: dict) -> dict:
            out = dict(status)
            if "now_utc" not in out:
                out["now_utc"] = self._services.clock.now_utc_iso()
            if "clock_source" not in out:
                out["clock_source"] = _clock_source()
            return out

        def _with_safe_mode(status: dict, *, reason_code: str) -> dict:
            """
            0.5.1: SAFE MODE + degradation states are first-class diagnostics.

            Contract (docs):
            - safe_mode: bool
            - safe_mode_status: NORMAL | DEGRADED
            - safe_mode_reasons: list[str]
            - safe_mode_reason_counts: dict[str, int]
            - safe_mode_primary_reason: str | None
            - primary_reason_code: str
            """
            out = dict(status)

            reasons: list[str] = []

            # Primary reason: non-OK result is always a degradation signal.
            if reason_code and reason_code != "OK":
                reasons.append(str(reason_code))

            # Artifact-level degradations (if present in status payload).
            # Only "hard" artifact degradations trigger SAFE MODE.
            # Missing state is allowed (read-only status can still be OK).
            hard = {"INCOMPATIBLE", "CORRUPT", "BAD_META", "BAD_FORMAT", "BAD_SCHEMA_VERSION"}

            snap_st = out.get("snapshot_artifact_status")
            if isinstance(snap_st, str) and snap_st in hard:
                rc = f"SNAPSHOT_{snap_st}"
                # 0.5.5: avoid logical duplicates with primary reason_code
                if rc != str(reason_code):
                    reasons.append(rc)

            state_st = out.get("state_artifact_status")
            if isinstance(state_st, str) and state_st in hard:
                rc = f"STATE_{state_st}"
                # 0.5.5: avoid logical duplicates with primary reason_code
                if rc != str(reason_code):
                    reasons.append(rc)

            # 0.5.3: Risk precheck violations are degradation signals (diagnostics-only).
            rp = out.get("risk_precheck")
            if isinstance(rp, dict):
                vios = rp.get("violations")
                if isinstance(vios, list):
                    for v in vios:
                        if not isinstance(v, dict):
                            continue
                        rc = v.get("reason_code")
                        if isinstance(rc, str) and rc:
                            reasons.append(rc)

            # 0.5.9: risk_precheck contract invalid => soft degradation signal for SAFE MODE (diagnostics-only).
            rpv = out.get("risk_precheck_validation")
            if isinstance(rpv, dict):
                ok = rpv.get("ok")
                if ok is False:
                    reasons.append("RISK_PRECHECK_CONTRACT_INVALID")

            # 0.5.5: reason counts are computed from raw degradation signals (before de-dup).
            reason_counts: dict[str, int] = {}
            for r in reasons:
                rr = str(r)
                reason_counts[rr] = int(reason_counts.get(rr, 0)) + 1

            # Deduplicate, stable order.
            seen = set()
            uniq: list[str] = []
            for r in reasons:
                if r in seen:
                    continue
                seen.add(r)
                uniq.append(r)

            safe = bool(uniq)  # Any reason => SAFE MODE (degraded).

            # 0.5.5: stable "primary" reason for SAFE MODE (UI/ops).
            # Priority is fixed to avoid accidental ordering dependence.
            safe_mode_primary_reason = None
            if safe:
                priority = [
                    "SNAPSHOT_INCOMPATIBLE",
                    "SNAPSHOT_CORRUPT",
                    "STATE_CORRUPT",
                    "STATE_INCOMPATIBLE",
                    "RISK_DATA_STALE",
                    "RISK_PRECHECK_CONTRACT_INVALID",
                    "RISK_FEED_LATENCY_HIGH",
                ]
                for p in priority:
                    if p in uniq:
                        safe_mode_primary_reason = p
                        break
                if safe_mode_primary_reason is None:
                    safe_mode_primary_reason = sorted([str(x) for x in uniq])[0] if uniq else None

            # 0.6.23: SAFE MODE v2 scaffold (diagnostics-only; no enforcement).
            # Keeps legacy flat fields for backward compatibility.
            priority_version = 1
            priority_inventory = [
                "SNAPSHOT_INCOMPATIBLE",
                "SNAPSHOT_CORRUPT",
                "STATE_CORRUPT",
                "STATE_INCOMPATIBLE",
                "RISK_DATA_STALE",
                "RISK_PRECHECK_CONTRACT_INVALID",
                "RISK_FEED_LATENCY_HIGH",
            ]

            def _severity(code: str) -> str:
                # "hard" artifact degradations + key risk signals are treated as HARD (diagnostics label).
                if code in {
                    "SNAPSHOT_INCOMPATIBLE",
                    "SNAPSHOT_CORRUPT",
                    "STATE_CORRUPT",
                    "STATE_INCOMPATIBLE",
                    "RISK_DATA_STALE",
                    "RISK_FEED_LATENCY_HIGH",
                }:
                    return "HARD"
                return "SOFT"

            signals: list[dict] = []
            if safe:
                # Stable signal ordering: priority inventory first, then the rest sorted.
                ordered: list[str] = []
                for p in priority_inventory:
                    if p in uniq:
                        ordered.append(p)
                for r in sorted([str(x) for x in uniq]):
                    if r not in ordered:
                        ordered.append(r)

                for code in ordered:
                    signals.append(
                        {
                            "code": str(code),
                            "count": int(reason_counts.get(str(code), 0)),
                            "severity": _severity(str(code)),
                            "priority": int(priority_inventory.index(str(code))) if str(code) in priority_inventory else None,
                        }
                    )

            safe_mode_v2 = {
                "version": 2,
                "status": "DEGRADED" if safe else "NORMAL",
                "signals": list(signals),
                "primary_reason": safe_mode_primary_reason,
                "primary_reason_code": str(reason_code) if reason_code else "UNKNOWN",
                "reason_priority_version": int(priority_version),
                "reason_priority_inventory": list(priority_inventory),
                # Preview-only: must not affect REAL execution loop / arming in 0.6.x.
                "enforcement_preview": {
                    "would_deny_real_arm": bool(safe),
                    "would_deny_real_execute": bool(safe),
                    "note": "preview-only (0.6.x diagnostics scaffold)",
                },
            }
            out["safe_mode_v2"] = dict(safe_mode_v2)
            out["safe_mode"] = safe
            out["safe_mode_status"] = "DEGRADED" if safe else "NORMAL"
            out["safe_mode_reasons"] = uniq
            out["safe_mode_reason_counts"] = dict(reason_counts) if safe else {}
            out["safe_mode_primary_reason"] = safe_mode_primary_reason
            out["primary_reason_code"] = str(reason_code) if reason_code else "UNKNOWN"
            return out

        def _with_freshness(status: dict, *, snapshot_ts_utc: str) -> dict:
            """
            0.8.0: snapshot freshness surface (derived; read-only).

            Contract (status fields):
              - snapshot_age_sec: int | None
              - snapshot_age_bucket: "FRESH" | "STALE" | "UNKNOWN"
              - snapshot_age_threshold_sec: int
            """
            out = dict(status)

            threshold_sec = 30  # conservative default; UI/ops signal only (no enforcement)

            now_s = out.get("now_utc")
            snap_s = snapshot_ts_utc

            age_sec = None
            try:
                from datetime import datetime

                now_dt = datetime.fromisoformat(str(now_s)) if isinstance(now_s, str) and now_s else None
                snap_dt = datetime.fromisoformat(str(snap_s)) if isinstance(snap_s, str) and snap_s else None
                if now_dt is not None and snap_dt is not None:
                    delta = (now_dt - snap_dt).total_seconds()
                    # Guard against negative drift; freshness is diagnostic-only.
                    age_sec = int(delta) if delta >= 0 else 0
            except Exception:
                age_sec = None

            out["snapshot_age_threshold_sec"] = int(threshold_sec)

            if isinstance(age_sec, int):
                out["snapshot_age_sec"] = int(age_sec)
                out["snapshot_age_bucket"] = "FRESH" if int(age_sec) <= int(threshold_sec) else "STALE"
            else:
                out["snapshot_age_sec"] = None
                out["snapshot_age_bucket"] = "UNKNOWN"

            return out

        def _with_notifications(status: dict) -> dict:
            """
            0.8.0: operator notifications surface (derived; read-only).

            Contract:
              notifications: list[dict]
                - code: str
                  severity: INFO | WARN | BLOCK
                  message: str
                  details: dict
            """
            out = dict(status)

            notes: list[dict] = []

            def _add(code: str, severity: str, message: str, details: dict | None = None) -> None:
                notes.append(
                    {
                        "code": str(code),
                        "severity": str(severity),
                        "message": str(message),
                        "details": dict(details or {}),
                    }
                )

            # Snapshot freshness
            if out.get("snapshot_age_bucket") == "STALE":
                _add(
                    code="SNAPSHOT_STALE",
                    severity="WARN",
                    message="Snapshot is stale (age above threshold).",
                    details={
                        "snapshot_age_sec": out.get("snapshot_age_sec"),
                        "threshold_sec": out.get("snapshot_age_threshold_sec"),
                    },
                )

            # Artifact statuses (diagnostics-only labels)
            hard = {"INCOMPATIBLE", "CORRUPT", "BAD_META", "BAD_FORMAT", "BAD_SCHEMA_VERSION"}
            snap_st = out.get("snapshot_artifact_status")
            if isinstance(snap_st, str) and snap_st in hard:
                _add(
                    code=f"SNAPSHOT_{snap_st}",
                    severity="BLOCK",
                    message=f"Snapshot artifact status is {snap_st}.",
                    details={"snapshot_artifact_status": snap_st},
                )

            state_st = out.get("state_artifact_status")
            if isinstance(state_st, str) and state_st in hard:
                _add(
                    code=f"STATE_{state_st}",
                    severity="BLOCK",
                    message=f"State artifact status is {state_st}.",
                    details={"state_artifact_status": state_st},
                )

            # SAFE MODE summary (derived)
            sm2 = out.get("safe_mode_v2")
            if isinstance(sm2, dict):
                if sm2.get("status") == "DEGRADED":
                    _add(
                        code="SAFE_MODE_DEGRADED",
                        severity="WARN",
                        message="SAFE MODE is DEGRADED (diagnostics-only surface).",
                        details={
                            "primary_reason": sm2.get("primary_reason"),
                            "primary_reason_code": sm2.get("primary_reason_code"),
                        },
                    )

            # REAL operator gate blockers (if present in snapshot status)
            rog = out.get("real_operator_gate")
            if isinstance(rog, dict):
                blockers = rog.get("blockers")
                if isinstance(blockers, list):
                    for b in blockers:
                        if not isinstance(b, dict):
                            continue
                        code = b.get("code")
                        sev = b.get("severity")
                        if not isinstance(code, str) or not code:
                            continue
                        if not isinstance(sev, str) or not sev:
                            sev = "INFO"
                        # Normalize severity vocabulary to INFO/WARN/BLOCK.
                        sev2 = "BLOCK" if sev == "BLOCK" else ("WARN" if sev in {"WARN"} else "INFO")
                        _add(
                            code=f"REAL_GATE_{code}",
                            severity=sev2,
                            message=f"REAL operator gate blocker: {code}.",
                            details={"blocker": dict(b)},
                        )

            # 0.9.3: REAL risk execution gate blockers (if present in snapshot status)
            rreg = out.get("real_risk_execution_gate")
            if isinstance(rreg, dict):
                blockers = rreg.get("blockers")
                if isinstance(blockers, list):
                    for b in blockers:
                        if not isinstance(b, dict):
                            continue
                        code = b.get("code")
                        sev = b.get("severity")
                        if not isinstance(code, str) or not code:
                            continue
                        if not isinstance(sev, str) or not sev:
                            sev = "BLOCK"
                        sev2 = "BLOCK" if sev == "BLOCK" else ("WARN" if sev in {"WARN"} else "INFO")
                        _add(
                            code=f"REAL_RISK_GATE_{code}",
                            severity=sev2,
                            message=f"REAL risk execution gate blocker: {code}.",
                            details={"blocker": dict(b)},
                        )

            out["notifications"] = list(notes)
            return out

        def _with_notification_history(status: dict, *, limit: int = 200) -> dict:
            """
            0.8.1: notification history (derived; read-only).
            Source: events.jsonl (storage.iter_events tail)

            0.8.7: human-readable journal tail (derived; read-only).
            Source: the same events.jsonl tail, rendered as operator-facing entries.

            Contract:
              notification_history_limit: int
              notification_history: list[dict]
                - ts_utc: str
                  code: str
                  severity: INFO | WARN | BLOCK
                  message: str
                  details: dict

              journal_tail_limit: int
              journal_tail: list[dict]
                - ts_utc: str
                  event_type: str
                  reason_code: str
                  source: str
                  severity: INFO | WARN | BLOCK
                  summary: str
                  details: dict

              journal_export: dict
                - version: int
                  format: text/plain
                  generated_from: journal_tail
                  entries: int
                  body: str
            """
            out = dict(status)

            lim = int(limit) if int(limit) > 0 else 200
            out["notification_history_limit"] = int(lim)
            out["journal_tail_limit"] = int(lim)

            evs = list(self._services.storage.iter_events(limit=lim))
            hist: list[dict] = []
            journal: list[dict] = []

            def _add(ts_utc: str, code: str, severity: str, message: str, details: dict | None = None) -> None:
                hist.append(
                    {
                        "ts_utc": str(ts_utc),
                        "code": str(code),
                        "severity": str(severity),
                        "message": str(message),
                        "details": dict(details or {}),
                    }
                )

            def _add_journal(
                ts_utc: str,
                *,
                event_type: str,
                reason_code: str,
                source: str,
                severity: str,
                summary: str,
                details: dict | None = None,
            ) -> None:
                journal.append(
                    {
                        "ts_utc": str(ts_utc),
                        "event_type": str(event_type),
                        "reason_code": str(reason_code),
                        "source": str(source),
                        "severity": str(severity),
                        "summary": str(summary),
                        "details": dict(details or {}),
                    }
                )

            def _journal_export_line(entry: dict) -> str:
                ts = str(entry.get("ts_utc", "") or "")
                sev = str(entry.get("severity", "INFO") or "INFO").upper()
                event_type = str(entry.get("event_type", "") or "")
                summary = str(entry.get("summary", "") or "")
                reason_code = str(entry.get("reason_code", "") or "")
                source = str(entry.get("source", "") or "")
                meta: list[str] = []
                if reason_code:
                    meta.append(f"reason={reason_code}")
                if source:
                    meta.append(f"source={source}")
                tail = f" ({', '.join(meta)})" if meta else ""
                if ts:
                    return f"{ts} [{sev}] {event_type}: {summary}{tail}"
                return f"[{sev}] {event_type}: {summary}{tail}"

            for ev in evs:
                typ = str(ev.type)
                rc = str(ev.reason_code)
                src = str(ev.source)
                payload = dict(ev.payload or {})

                if typ == EventType.SYSTEM_BOOT.value:
                    _add(
                        ev.ts_utc,
                        code="SYSTEM_BOOT",
                        severity="INFO",
                        message=f"SYSTEM_BOOT: {rc}",
                        details={"reason_code": rc, "source": ev.source, "correlation_id": ev.correlation_id},
                    )
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity="INFO",
                        summary=f"SYSTEM_BOOT started ({rc}).",
                        details={
                            "boot_mode": payload.get("boot_mode"),
                            "ts_boot_utc": payload.get("ts_boot_utc"),
                            "correlation_id": ev.correlation_id,
                        },
                    )
                    continue

                if typ == EventType.SYSTEM_SHUTDOWN.value:
                    _add(
                        ev.ts_utc,
                        code="SYSTEM_SHUTDOWN",
                        severity="WARN",
                        message=f"SYSTEM_SHUTDOWN: {rc}",
                        details={"reason_code": rc, "source": ev.source, "correlation_id": ev.correlation_id},
                    )
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity="WARN",
                        summary=f"SYSTEM_SHUTDOWN recorded ({rc}).",
                        details={"correlation_id": ev.correlation_id},
                    )
                    continue

                if typ == EventType.SNAPSHOT_BUILT.value:
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity="INFO",
                        summary="Snapshot built successfully.",
                        details={
                            "snapshot_kind": payload.get("snapshot_kind"),
                            "snapshot_version": payload.get("snapshot_version"),
                            "events_count": payload.get("events_count"),
                        },
                    )
                    continue

                if typ == EventType.CONSISTENCY_CHECK.value:
                    ok = bool(payload.get("ok", False))
                    sev = "INFO" if ok else "WARN"
                    _add(
                        ev.ts_utc,
                        code="CONSISTENCY_CHECK",
                        severity=sev,
                        message=("Consistency check OK." if ok else "Consistency check has violations."),
                        details={
                            "reason_code": rc,
                            "ok": ok,
                            "issues_count": payload.get("issues_count"),
                            "ts_snapshot_utc": payload.get("ts_snapshot_utc"),
                        },
                    )
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity=sev,
                        summary=("Consistency check OK." if ok else "Consistency check has violations."),
                        details={
                            "ok": ok,
                            "issues_count": payload.get("issues_count"),
                            "ts_snapshot_utc": payload.get("ts_snapshot_utc"),
                        },
                    )
                    continue

                if typ == EventType.REAL_INTENT_CREATED.value:
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity="INFO",
                        summary="REAL intent created.",
                        details={
                            "intent_id": payload.get("intent_id"),
                            "strategy_id": payload.get("strategy_id"),
                            "symbol": payload.get("symbol"),
                        },
                    )
                    continue

                if typ == EventType.REAL_INTENT_EVALUATED.value:
                    allowed = bool(payload.get("allowed", False))
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity=("INFO" if allowed else "WARN"),
                        summary=("REAL intent evaluated: allowed." if allowed else "REAL intent evaluated: blocked."),
                        details={
                            "allowed": allowed,
                            "intent_id": payload.get("intent_id"),
                            "policy_reason_code": payload.get("policy_reason_code"),
                        },
                    )
                    continue

                if typ == EventType.REAL_INTENT_CONFIRMED.value:
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity="INFO",
                        summary="REAL intent confirmed by operator.",
                        details={
                            "intent_id": payload.get("intent_id"),
                            "confirm_token": payload.get("confirm_token"),
                        },
                    )
                    continue

                if typ == EventType.REAL_EXECUTION_REQUESTED.value:
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity="INFO",
                        summary="REAL execution requested.",
                        details={
                            "intent_id": payload.get("intent_id"),
                            "command_id": payload.get("command_id"),
                        },
                    )
                    continue

                if typ == EventType.REAL_EXECUTION_DECIDED.value:
                    allowed = bool(payload.get("allowed", False))
                    sev = "INFO" if allowed else "BLOCK"
                    _add(
                        ev.ts_utc,
                        code="REAL_EXECUTION_DECIDED",
                        severity=sev,
                        message=("REAL execution allowed (skeleton)." if allowed else "REAL execution denied (gated)."),
                        details={
                            "reason_code": rc,
                            "allowed": allowed,
                            "status": payload.get("status"),
                            "intent_id": payload.get("intent_id"),
                            "command_id": payload.get("command_id"),
                            "details": payload.get("details"),
                        },
                    )
                    _add_journal(
                        ev.ts_utc,
                        event_type=typ,
                        reason_code=rc,
                        source=src,
                        severity=sev,
                        summary=("REAL execution allowed (skeleton)." if allowed else "REAL execution denied (gated)."),
                        details={
                            "allowed": allowed,
                            "status": payload.get("status"),
                            "intent_id": payload.get("intent_id"),
                            "command_id": payload.get("command_id"),
                        },
                    )
                    continue

                _add_journal(
                    ev.ts_utc,
                    event_type=typ,
                    reason_code=rc,
                    source=src,
                    severity="INFO",
                    summary=f"{typ}: {rc}",
                    details={"correlation_id": ev.correlation_id},
                )

            export_lines = [_journal_export_line(entry) for entry in journal if isinstance(entry, dict)]
            out["notification_history"] = list(hist)
            out["journal_tail"] = list(journal)
            out["journal_export"] = {
                "version": 1,
                "format": "text/plain",
                "generated_from": "journal_tail",
                "entries": len(journal),
                "body": "\n".join(export_lines),
            }
            return out

        def _with_incident_replay_readiness(status: dict) -> dict:
            """
            0.8.10: incident / replay readiness surface (derived; read-only).

            Best-effort source:
            - runtime_root/replays/*.meta.json
            - runtime_root/replays/*.events.jsonl
            - runtime_root/replays/*.decision_trace.jsonl
            - runtime_root/replays/compare_*.json
            - runtime_root/replays/incidents/incident_*.json

            Contract:
              incident_replay_readiness: {
                version: int,
                status: EMPTY | PARTIAL | READY | UNAVAILABLE,
                summary: str,
                replays_dir_exists: bool,
                incidents_dir_exists: bool,
                replay_meta_count: int,
                replay_events_count: int,
                decision_trace_count: int,
                compare_report_count: int,
                incident_count: int,
                latest_compare_report: dict | None,
                latest_incident: dict | None,
              }
            """
            out = dict(status)

            surface = {
                "version": 1,
                "status": "UNAVAILABLE",
                "summary": "Incident/replay readiness is unavailable.",
                "replays_dir_exists": False,
                "incidents_dir_exists": False,
                "replay_meta_count": 0,
                "replay_events_count": 0,
                "decision_trace_count": 0,
                "compare_report_count": 0,
                "incident_count": 0,
                "latest_compare_report": None,
                "latest_incident": None,
            }

            raw_root = getattr(self._services.storage, "_root", None)
            if raw_root is None:
                out["incident_replay_readiness"] = dict(surface)
                return out

            try:
                import json
                from pathlib import Path

                root = Path(raw_root)
                replays_dir = root / "replays"
                incidents_dir = replays_dir / "incidents"

                surface["replays_dir_exists"] = bool(replays_dir.exists())
                surface["incidents_dir_exists"] = bool(incidents_dir.exists())

                if replays_dir.exists():
                    meta_files = sorted(replays_dir.glob("*.meta.json"))
                    events_files = sorted(replays_dir.glob("*.events.jsonl"))
                    trace_files = sorted(replays_dir.glob("*.decision_trace.jsonl"))
                    compare_files = sorted(replays_dir.glob("compare_*.json"))

                    surface["replay_meta_count"] = int(len(meta_files))
                    surface["replay_events_count"] = int(len(events_files))
                    surface["decision_trace_count"] = int(len(trace_files))
                    surface["compare_report_count"] = int(len(compare_files))

                    if compare_files:
                        latest_compare_path = compare_files[-1]
                        latest_compare_data = {}
                        try:
                            latest_compare_data = json.loads(latest_compare_path.read_text(encoding="utf-8"))
                        except Exception:
                            latest_compare_data = {}

                        diffs = latest_compare_data.get("diffs")
                        if not isinstance(diffs, list):
                            diffs = []

                        surface["latest_compare_report"] = {
                            "name": latest_compare_path.name,
                            "status": str(latest_compare_data.get("status", "")),
                            "compared_at_utc": str(latest_compare_data.get("compared_at_utc", "")),
                            "strict_trace": bool(latest_compare_data.get("strict_trace", False)),
                            "diffs": [str(x) for x in diffs if isinstance(x, str) and x],
                        }

                if incidents_dir.exists():
                    incident_files = sorted(incidents_dir.glob("incident_*.json"))
                    surface["incident_count"] = int(len(incident_files))

                    if incident_files:
                        latest_incident_path = incident_files[-1]
                        latest_incident_data = {}
                        try:
                            latest_incident_data = json.loads(latest_incident_path.read_text(encoding="utf-8"))
                        except Exception:
                            latest_incident_data = {}

                        run_ids = latest_incident_data.get("run_ids")
                        if not isinstance(run_ids, list):
                            run_ids = []

                        surface["latest_incident"] = {
                            "name": latest_incident_path.name,
                            "incident_kind": str(latest_incident_data.get("incident_kind", "")),
                            "status": str(latest_incident_data.get("status", "")),
                            "created_at_utc": str(latest_incident_data.get("created_at_utc", "")),
                            "run_ids": [str(x) for x in run_ids if isinstance(x, str) and x],
                        }

                replay_artifacts_total = (
                    int(surface["replay_meta_count"])
                    + int(surface["replay_events_count"])
                    + int(surface["decision_trace_count"])
                    + int(surface["compare_report_count"])
                    + int(surface["incident_count"])
                )

                if int(surface["compare_report_count"]) > 0 and int(surface["incident_count"]) > 0:
                    surface["status"] = "READY"
                elif replay_artifacts_total > 0:
                    surface["status"] = "PARTIAL"
                else:
                    surface["status"] = "EMPTY"

                surface["summary"] = (
                    f"meta={int(surface['replay_meta_count'])} "
                    f"events={int(surface['replay_events_count'])} "
                    f"trace={int(surface['decision_trace_count'])} "
                    f"compare={int(surface['compare_report_count'])} "
                    f"incidents={int(surface['incident_count'])}"
                )
            except Exception:
                surface["status"] = "UNAVAILABLE"
                surface["summary"] = "Incident/replay readiness scan failed."

            out["incident_replay_readiness"] = dict(surface)
            return out

        def _with_safe_mode_explain(status: dict) -> dict:
            """
            0.8.12: SAFE MODE explain diagnostics surface (derived; read-only).

            Contract:
              safe_mode_explain: {
                version: int,
                status: NORMAL | DEGRADED,
                summary: str,
                primary_reason_code: str,
                primary_reason_text: str | None,
                recommended_operator_action: str,
                reasons: list[{
                  code: str,
                  text: str | None,
                  severity: str,
                  count: int,
                  priority: int | None,
                }],
              }
            """
            out = dict(status)

            sm2 = out.get("safe_mode_v2") or {}
            if not isinstance(sm2, dict):
                sm2 = {}

            registry = out.get("policy_reason_registry") or {}
            if not isinstance(registry, dict):
                registry = {}
            reason_codes = registry.get("codes") or {}
            if not isinstance(reason_codes, dict):
                reason_codes = {}

            signals = sm2.get("signals") or []
            if not isinstance(signals, list):
                signals = []

            reasons: list[dict] = []
            for sig in signals:
                if not isinstance(sig, dict):
                    continue
                code = sig.get("code")
                if not isinstance(code, str) or not code:
                    continue
                desc = reason_codes.get(code)
                reasons.append(
                    {
                        "code": str(code),
                        "text": str(desc) if isinstance(desc, str) and desc else None,
                        "severity": str(sig.get("severity", "SOFT")),
                        "count": int(sig.get("count", 0)),
                        "priority": int(sig.get("priority")) if isinstance(sig.get("priority"), int) else None,
                    }
                )

            primary_reason_code = sm2.get("primary_reason")
            if not isinstance(primary_reason_code, str) or not primary_reason_code:
                primary_reason_code = out.get("safe_mode_primary_reason")
            if not isinstance(primary_reason_code, str) or not primary_reason_code:
                primary_reason_code = out.get("primary_reason_code")
            if not isinstance(primary_reason_code, str) or not primary_reason_code:
                primary_reason_code = "OK"

            primary_reason_text = reason_codes.get(primary_reason_code)
            if not isinstance(primary_reason_text, str) or not primary_reason_text:
                primary_reason_text = None

            status_value = str(sm2.get("status", out.get("safe_mode_status", "NORMAL")))
            if status_value not in {"NORMAL", "DEGRADED"}:
                status_value = "DEGRADED" if bool(out.get("safe_mode")) else "NORMAL"

            def _recommended_action(code: str, status_value: str) -> str:
                if status_value != "DEGRADED":
                    return "No operator action required."
                if code.startswith("SNAPSHOT_") or code.startswith("STATE_"):
                    return "Inspect snapshot/state artifacts before re-arming REAL."
                if code.startswith("RISK_"):
                    return "Verify market/risk inputs before re-arming REAL."
                if code == "OK":
                    return "Review SAFE MODE signals before re-arming REAL."
                return "Review blocking reason and operator diagnostics before re-arming REAL."

            blockers_s = ",".join([str(x.get("code")) for x in reasons if isinstance(x, dict) and x.get("code")]) or "-"
            summary = (
                f"status={status_value} primary={primary_reason_code} "
                f"signals={len(reasons)} blockers={blockers_s}"
            )

            out["safe_mode_explain"] = {
                "version": 1,
                "status": status_value,
                "summary": summary,
                "primary_reason_code": str(primary_reason_code),
                "primary_reason_text": primary_reason_text,
                "recommended_operator_action": _recommended_action(str(primary_reason_code), status_value),
                "reasons": reasons,
            }
            return out

        def _with_operator_status_overview(status: dict) -> dict:
            """
            0.8.13: operator-facing system status overview surface (derived; read-only).

            Contract:
              operator_status_overview: {
                version: int,
                status: READY | ATTENTION | DEGRADED | BLOCKED,
                focus_area: NORMAL | SAFE_MODE | COLD_START | INCIDENT_REPLAY,
                summary: str,
                headline: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                active_blockers: list[str],
                requires_operator_attention: bool,
                snapshot_freshness: str | None,
              }
            """
            out = dict(status)

            smx = out.get("safe_mode_explain") or {}
            if not isinstance(smx, dict):
                smx = {}

            cs = out.get("cold_start_diagnostics") or {}
            if not isinstance(cs, dict):
                cs = {}

            irr = out.get("incident_replay_readiness") or {}
            if not isinstance(irr, dict):
                irr = {}

            rog = out.get("real_operator_gate") or {}
            if not isinstance(rog, dict):
                rog = {}

            blockers = rog.get("blockers") or []
            if not isinstance(blockers, list):
                blockers = []

            blocker_codes: list[str] = []
            for item in blockers:
                if not isinstance(item, dict):
                    continue
                code = item.get("code")
                if isinstance(code, str) and code:
                    blocker_codes.append(code)

            safe_mode_status = str(smx.get("status", out.get("safe_mode_status", "NORMAL")))
            cold_status = str(cs.get("status", "UNKNOWN"))
            irr_status = str(irr.get("status", "UNAVAILABLE"))
            snapshot_freshness = out.get("snapshot_freshness")
            snapshot_freshness_s = str(snapshot_freshness) if isinstance(snapshot_freshness, str) and snapshot_freshness else None

            focus_area = "NORMAL"
            status_value = "READY"
            headline = "System ready for operator monitoring."
            primary_reason_code = "OK"
            recommended_operator_action = "Continue monitoring."
            requires_attention = False

            if cold_status == "BLOCKED":
                focus_area = "COLD_START"
                status_value = "BLOCKED"
                primary_reason_code = str(cs.get("primary_reason_code", "SNAPSHOT_INCOMPATIBLE"))
                headline = "Cold start is blocked."
                recommended_operator_action = "Resolve cold start blocker before relying on runtime state."
                requires_attention = True
            elif safe_mode_status == "DEGRADED":
                focus_area = "SAFE_MODE"
                status_value = "DEGRADED"
                primary_reason_code = str(smx.get("primary_reason_code", out.get("safe_mode_primary_reason", "UNKNOWN")))
                headline = "SAFE MODE requires operator attention."
                recommended_operator_action = str(
                    smx.get("recommended_operator_action", "Review SAFE MODE diagnostics before re-arming REAL.")
                )
                requires_attention = True
            elif cold_status == "DEGRADED":
                focus_area = "COLD_START"
                status_value = "DEGRADED"
                primary_reason_code = str(cs.get("primary_reason_code", "STATE_RESTORED"))
                headline = "System started with degraded cold start path."
                recommended_operator_action = "Review cold start diagnostics before relying on restored state."
                requires_attention = True
            elif blocker_codes:
                focus_area = "NORMAL"
                status_value = "ATTENTION"
                primary_reason_code = blocker_codes[0]
                headline = "Operator workflow has active blockers."
                recommended_operator_action = "Review operator blockers and required actions."
                requires_attention = True
            elif irr_status in {"EMPTY", "UNAVAILABLE", "PARTIAL"}:
                focus_area = "INCIDENT_REPLAY"
                status_value = "ATTENTION"
                primary_reason_code = "INCIDENT_REPLAY_NOT_READY"
                headline = "Incident / replay artifacts are not fully ready."
                recommended_operator_action = "Verify replay and incident artifacts if investigation readiness is required."
                requires_attention = True

            if snapshot_freshness_s == "STALE" and status_value == "READY":
                status_value = "ATTENTION"
                focus_area = "NORMAL"
                primary_reason_code = "SNAPSHOT_STALE"
                headline = "Snapshot is stale."
                recommended_operator_action = "Refresh runtime snapshot before making operator decisions."
                requires_attention = True

            blockers_s = ",".join(blocker_codes) or "-"
            summary = (
                f"status={status_value} focus={focus_area} primary={primary_reason_code} "
                f"safe_mode={safe_mode_status} cold_start={cold_status} replay={irr_status} blockers={blockers_s}"
            )

            out["operator_status_overview"] = {
                "version": 1,
                "status": status_value,
                "focus_area": focus_area,
                "summary": summary,
                "headline": headline,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "active_blockers": blocker_codes,
                "requires_operator_attention": requires_attention,
                "snapshot_freshness": snapshot_freshness_s,
            }
            return out

        def _with_replay_analysis(status: dict) -> dict:
            """
            0.8.14: replay analysis surface (derived; read-only).

            Contract:
              replay_analysis: {
                version: int,
                status: READY | ATTENTION | MISMATCH | UNAVAILABLE,
                replay_used: bool,
                investigation_ready: bool,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                latest_compare_status: str | None,
                latest_incident_status: str | None,
                latest_compare_diffs: list[str],
              }
            """
            out = dict(status)

            irr = out.get("incident_replay_readiness") or {}
            if not isinstance(irr, dict):
                irr = {}

            cs = out.get("cold_start_diagnostics") or {}
            if not isinstance(cs, dict):
                cs = {}

            ovs = out.get("operator_status_overview") or {}
            if not isinstance(ovs, dict):
                ovs = {}

            irr_status = str(irr.get("status", "UNAVAILABLE"))
            replay_used = bool(cs.get("replay_used", False))
            latest_compare = irr.get("latest_compare_report") or {}
            if not isinstance(latest_compare, dict):
                latest_compare = {}

            latest_incident = irr.get("latest_incident") or {}
            if not isinstance(latest_incident, dict):
                latest_incident = {}

            latest_compare_status_raw = latest_compare.get("status")
            latest_compare_status = (
                str(latest_compare_status_raw)
                if isinstance(latest_compare_status_raw, str) and latest_compare_status_raw
                else None
            )

            latest_incident_status_raw = latest_incident.get("status")
            latest_incident_status = (
                str(latest_incident_status_raw)
                if isinstance(latest_incident_status_raw, str) and latest_incident_status_raw
                else None
            )

            latest_compare_diffs = latest_compare.get("diffs") or []
            if not isinstance(latest_compare_diffs, list):
                latest_compare_diffs = []
            latest_compare_diffs = [str(x) for x in latest_compare_diffs if isinstance(x, str) and x]

            status_value = "READY"
            primary_reason_code = "OK"
            recommended_operator_action = "No replay action required."
            investigation_ready = False

            if irr_status in {"UNAVAILABLE", "EMPTY"}:
                status_value = "UNAVAILABLE"
                primary_reason_code = "INCIDENT_REPLAY_NOT_READY"
                recommended_operator_action = "Collect replay artifacts before relying on replay analysis."
            elif latest_compare_status == "MISMATCH":
                status_value = "MISMATCH"
                primary_reason_code = "REPLAY_COMPARE_MISMATCH"
                recommended_operator_action = "Inspect compare diffs and incident artifacts before trusting replay parity."
                investigation_ready = True
            elif latest_incident_status in {"OPEN", "MISMATCH", "FAILED"}:
                status_value = "ATTENTION"
                primary_reason_code = "INCIDENT_REQUIRES_REVIEW"
                recommended_operator_action = "Review latest incident details and replay artifacts."
                investigation_ready = True
            elif irr_status == "PARTIAL":
                status_value = "ATTENTION"
                primary_reason_code = "INCIDENT_REPLAY_PARTIAL"
                recommended_operator_action = "Complete replay artifacts to improve investigation quality."
            elif replay_used:
                status_value = "ATTENTION"
                primary_reason_code = "REPLAY_PATH_USED"
                recommended_operator_action = "Review replay-based startup path before relying on restored behaviour."
                investigation_ready = True
            else:
                status_value = "READY"
                primary_reason_code = "OK"
                recommended_operator_action = "Replay and incident artifacts are ready if investigation is needed."
                investigation_ready = bool(
                    irr_status == "READY"
                    and (
                        int(irr.get("compare_report_count", 0)) > 0
                        or int(irr.get("incident_count", 0)) > 0
                        or int(irr.get("decision_trace_count", 0)) > 0
                    )
                )

            operator_focus = str(ovs.get("focus_area", "NORMAL"))
            diffs_s = ",".join(latest_compare_diffs) or "-"
            summary = (
                f"status={status_value} replay_used={'yes' if replay_used else 'no'} "
                f"readiness={irr_status} compare={latest_compare_status or '-'} "
                f"incident={latest_incident_status or '-'} diffs={diffs_s} focus={operator_focus}"
            )

            out["replay_analysis"] = {
                "version": 1,
                "status": status_value,
                "replay_used": replay_used,
                "investigation_ready": investigation_ready,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "latest_compare_status": latest_compare_status,
                "latest_incident_status": latest_incident_status,
                "latest_compare_diffs": latest_compare_diffs,
            }
            return out

        def _with_incident_mode(status: dict) -> dict:
            """
            0.8.15: incident mode surface (derived; read-only).

            Contract:
              incident_mode: {
                version: int,
                status: INACTIVE | ACTIVE,
                active: bool,
                trigger: str,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                investigation_ready: bool,
                runtime_effect: NONE,
              }
            """
            out = dict(status)

            ra = out.get("replay_analysis") or {}
            if not isinstance(ra, dict):
                ra = {}

            ovs = out.get("operator_status_overview") or {}
            if not isinstance(ovs, dict):
                ovs = {}

            ra_status = str(ra.get("status", "UNAVAILABLE"))
            latest_incident_status = ra.get("latest_incident_status")
            if not isinstance(latest_incident_status, str) or not latest_incident_status:
                latest_incident_status = None

            active = False
            status_value = "INACTIVE"
            trigger = "NONE"
            primary_reason_code = "OK"
            recommended_operator_action = "Continue monitoring; incident mode is not active."

            if ra_status == "MISMATCH":
                active = True
                status_value = "ACTIVE"
                trigger = "REPLAY_COMPARE_MISMATCH"
                primary_reason_code = str(ra.get("primary_reason_code", "REPLAY_COMPARE_MISMATCH"))
                recommended_operator_action = str(
                    ra.get(
                        "recommended_operator_action",
                        "Inspect compare diffs and incident artifacts before trusting replay parity.",
                    )
                )
            elif latest_incident_status in {"OPEN", "MISMATCH", "FAILED"}:
                active = True
                status_value = "ACTIVE"
                trigger = "INCIDENT_REQUIRES_REVIEW"
                primary_reason_code = str(ra.get("primary_reason_code", "INCIDENT_REQUIRES_REVIEW"))
                recommended_operator_action = str(
                    ra.get(
                        "recommended_operator_action",
                        "Review latest incident details and replay artifacts.",
                    )
                )
            elif ra_status == "ATTENTION" and bool(ra.get("replay_used", False)):
                active = True
                status_value = "ACTIVE"
                trigger = "REPLAY_PATH_USED"
                primary_reason_code = str(ra.get("primary_reason_code", "REPLAY_PATH_USED"))
                recommended_operator_action = str(
                    ra.get(
                        "recommended_operator_action",
                        "Review replay-based startup path before relying on restored behaviour.",
                    )
                )

            investigation_ready = bool(ra.get("investigation_ready", False))
            focus_area = str(ovs.get("focus_area", "NORMAL"))
            summary = (
                f"status={status_value} active={'yes' if active else 'no'} trigger={trigger} "
                f"readiness={'READY' if investigation_ready else 'NOT_READY'} "
                f"replay_status={ra_status} focus={focus_area} incident={latest_incident_status or '-'}"
            )

            out["incident_mode"] = {
                "version": 1,
                "status": status_value,
                "active": active,
                "trigger": trigger,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "investigation_ready": investigation_ready,
                "runtime_effect": "NONE",
            }
            return out

        def _with_incident_timeline(status: dict) -> dict:
            """
            0.8.16: incident timeline surface (derived; read-only).

            Contract:
              incident_timeline: {
                version: int,
                status: READY | ATTENTION | EMPTY,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                item_count: int,
                items: list[dict],
              }
            """
            out = dict(status)

            irr = out.get("incident_replay_readiness") or {}
            if not isinstance(irr, dict):
                irr = {}

            ra = out.get("replay_analysis") or {}
            if not isinstance(ra, dict):
                ra = {}

            im = out.get("incident_mode") or {}
            if not isinstance(im, dict):
                im = {}

            items: list[dict] = []

            latest_compare = irr.get("latest_compare_report") or {}
            if not isinstance(latest_compare, dict):
                latest_compare = {}

            compare_name = latest_compare.get("name")
            compare_status = latest_compare.get("status")
            compare_at = latest_compare.get("compared_at_utc")
            compare_diffs = latest_compare.get("diffs") or []
            if not isinstance(compare_diffs, list):
                compare_diffs = []
            compare_diffs = [str(x) for x in compare_diffs if isinstance(x, str) and x]

            if isinstance(compare_name, str) and compare_name:
                items.append(
                    {
                        "kind": "compare_report",
                        "ts_utc": str(compare_at) if isinstance(compare_at, str) and compare_at else None,
                        "status": str(compare_status) if isinstance(compare_status, str) and compare_status else "UNKNOWN",
                        "title": str(compare_name),
                        "details": (", ".join(compare_diffs) if compare_diffs else "-"),
                    }
                )

            latest_incident = irr.get("latest_incident") or {}
            if not isinstance(latest_incident, dict):
                latest_incident = {}

            incident_name = latest_incident.get("name")
            incident_status = latest_incident.get("status")
            incident_kind = latest_incident.get("incident_kind")
            incident_at = latest_incident.get("created_at_utc")

            if isinstance(incident_name, str) and incident_name:
                items.append(
                    {
                        "kind": "incident",
                        "ts_utc": str(incident_at) if isinstance(incident_at, str) and incident_at else None,
                        "status": str(incident_status) if isinstance(incident_status, str) and incident_status else "UNKNOWN",
                        "title": str(incident_name),
                        "details": str(incident_kind) if isinstance(incident_kind, str) and incident_kind else "-",
                    }
                )

            incident_active = bool(im.get("active", False))
            if incident_active:
                items.append(
                    {
                        "kind": "incident_mode",
                        "ts_utc": None,
                        "status": str(im.get("status", "ACTIVE")),
                        "title": "Incident mode active",
                        "details": str(im.get("trigger", "UNKNOWN")),
                    }
                )

            def _sort_key(item: dict) -> tuple[int, str, str]:
                ts = item.get("ts_utc")
                has_ts = 1 if isinstance(ts, str) and ts else 0
                return (has_ts, str(ts or ""), str(item.get("title") or ""))

            items.sort(key=_sort_key, reverse=True)
            item_count = len(items)

            if item_count == 0:
                status_value = "EMPTY"
                primary_reason_code = "NO_INCIDENT_ACTIVITY"
                recommended_operator_action = "No incident timeline entries yet; continue monitoring."
            elif incident_active or str(ra.get("status", "UNAVAILABLE")) in {"ATTENTION", "MISMATCH"}:
                status_value = "ATTENTION"
                primary_reason_code = str(im.get("primary_reason_code") or ra.get("primary_reason_code") or "INCIDENT_REVIEW_ACTIVE")
                recommended_operator_action = str(
                    im.get("recommended_operator_action")
                    or ra.get("recommended_operator_action")
                    or "Review incident timeline and related diagnostics."
                )
            else:
                status_value = "READY"
                primary_reason_code = "OK"
                recommended_operator_action = "Timeline is available for review; no active incident action required."

            kinds = ",".join([str(x.get("kind")) for x in items]) or "-"
            summary = (
                f"status={status_value} items={item_count} incident_active={'yes' if incident_active else 'no'} "
                f"replay_status={str(ra.get('status', 'UNAVAILABLE'))} kinds={kinds}"
            )

            out["incident_timeline"] = {
                "version": 1,
                "status": status_value,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "item_count": item_count,
                "items": items,
            }
            return out

        def _with_explain_consistency(status: dict) -> dict:
            """
            0.8.17: explain consistency surface (derived; read-only).

            Contract:
              explain_consistency: {
                version: int,
                status: CONSISTENT | ATTENTION,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                issue_count: int,
                issues: list[str],
                surfaces_checked: list[str],
              }
            """
            out = dict(status)

            smx = out.get("safe_mode_explain") or {}
            if not isinstance(smx, dict):
                smx = {}

            ovs = out.get("operator_status_overview") or {}
            if not isinstance(ovs, dict):
                ovs = {}

            irr = out.get("incident_replay_readiness") or {}
            if not isinstance(irr, dict):
                irr = {}

            ra = out.get("replay_analysis") or {}
            if not isinstance(ra, dict):
                ra = {}

            im = out.get("incident_mode") or {}
            if not isinstance(im, dict):
                im = {}

            it = out.get("incident_timeline") or {}
            if not isinstance(it, dict):
                it = {}

            issues: list[str] = []
            irr_status = str(irr.get("status", "UNAVAILABLE"))
            ra_status = str(ra.get("status", "UNAVAILABLE"))
            replay_used = bool(ra.get("replay_used", False))
            incident_active = bool(im.get("active", False))
            timeline_items = int(it.get("item_count", 0)) if isinstance(it.get("item_count"), int) else 0
            safe_mode_status = str(smx.get("status", "NORMAL"))
            focus_area = str(ovs.get("focus_area", "NORMAL"))

            if replay_used and irr_status in {"UNAVAILABLE", "EMPTY"}:
                issues.append("REPLAY_USED_WITHOUT_ARTIFACTS")

            if ra_status == "MISMATCH" and not incident_active:
                issues.append("MISMATCH_WITHOUT_INCIDENT_MODE")

            if incident_active and timeline_items <= 0:
                issues.append("ACTIVE_INCIDENT_WITHOUT_TIMELINE")

            if safe_mode_status == "DEGRADED" and focus_area != "SAFE_MODE":
                issues.append("SAFE_MODE_OVERVIEW_MISMATCH")

            if issues:
                status_value = "ATTENTION"
                primary_reason_code = issues[0]
                issue_text = ",".join(issues)
                recommended_operator_action = (
                    "Review explain surfaces for consistency before trusting operator diagnostics: "
                    f"{issue_text}."
                )
            else:
                status_value = "CONSISTENT"
                primary_reason_code = "OK"
                recommended_operator_action = "Explain surfaces are internally consistent; continue monitoring."

            surfaces_checked = [
                "safe_mode_explain",
                "operator_status_overview",
                "incident_replay_readiness",
                "replay_analysis",
                "incident_mode",
                "incident_timeline",
            ]
            summary = (
                f"status={status_value} issues={len(issues)} replay_status={ra_status} "
                f"incident_active={'yes' if incident_active else 'no'} safe_mode={safe_mode_status} "
                f"focus={focus_area} irr={irr_status}"
            )

            out["explain_consistency"] = {
                "version": 1,
                "status": status_value,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "issue_count": len(issues),
                "issues": issues,
                "surfaces_checked": surfaces_checked,
            }
            return out

        def _with_operator_explain_summary(status: dict) -> dict:
            """
            0.8.18 / 0.8.45: operator explain summary surface (derived; read-only).

            Contract:
              operator_explain_summary: {
                version: int,
                status: OK | ATTENTION,
                operator_priority: NORMAL | MEDIUM | HIGH,
                requires_attention: bool,
                headline: str,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                workflow_status: IDLE | INTENT_ACTIVE | READY | BLOCKED | EXECUTION,
                workflow_stage: NONE | INTENT | CONFIRM | GATE | EXECUTION,
                workflow_intent_id: str,
                workflow_execution_status: str,
                workflow_last_step_type: str,
                workflow_blockers: list[str],
                workflow_actions_preview: list[str],
                workflow_checkpoint: str,
                workflow_ready_for_execution: bool,
                workflow_next_action: str,
                behavior_checkpoint: str,
                behavior_requires_attention: bool,
                behavior_summary: str,
                sources: list[str],
              }
            """
            out = dict(status)

            ovs = out.get("operator_status_overview") or {}
            if not isinstance(ovs, dict):
                ovs = {}

            ra = out.get("replay_analysis") or {}
            if not isinstance(ra, dict):
                ra = {}

            im = out.get("incident_mode") or {}
            if not isinstance(im, dict):
                im = {}

            it = out.get("incident_timeline") or {}
            if not isinstance(it, dict):
                it = {}

            ec = out.get("explain_consistency") or {}
            if not isinstance(ec, dict):
                ec = {}

            rog = out.get("real_operator_gate") or {}
            if not isinstance(rog, dict):
                rog = {}

            ric = out.get("real_intent_chain") or {}
            if not isinstance(ric, dict):
                ric = {}

            rea = out.get("real_execution_attempt") or {}
            if not isinstance(rea, dict):
                rea = {}

            row = out.get("real_operator_workflow") or {}
            if not isinstance(row, dict):
                row = {}

            ec_status = str(ec.get("status", "CONSISTENT"))
            ra_status = str(ra.get("status", "UNAVAILABLE"))
            incident_active = bool(im.get("active", False))
            timeline_items = int(it.get("item_count", 0)) if isinstance(it.get("item_count"), int) else 0
            focus_area = str(ovs.get("focus_area", "NORMAL"))

            if ec_status == "ATTENTION":
                status_value = "ATTENTION"
                operator_priority = "HIGH"
                primary_reason_code = str(ec.get("primary_reason_code", "EXPLAIN_INCONSISTENT"))
                recommended_operator_action = str(
                    ec.get(
                        "recommended_operator_action",
                        "Review explain surfaces for consistency before trusting operator diagnostics.",
                    )
                )
                headline = "Explain consistency requires attention."
            elif incident_active or ra_status in {"ATTENTION", "MISMATCH"}:
                status_value = "ATTENTION"
                operator_priority = "HIGH"
                primary_reason_code = str(
                    im.get("primary_reason_code")
                    or ra.get("primary_reason_code")
                    or ovs.get("primary_reason_code")
                    or "OPERATOR_ATTENTION"
                )
                recommended_operator_action = str(
                    im.get("recommended_operator_action")
                    or ra.get("recommended_operator_action")
                    or ovs.get("recommended_operator_action")
                    or "Review incident and replay diagnostics."
                )
                headline = f"Operator attention required: {primary_reason_code}."
            elif bool(ovs.get("requires_operator_attention", False)):
                status_value = "ATTENTION"
                operator_priority = "MEDIUM"
                primary_reason_code = str(ovs.get("primary_reason_code", "OPERATOR_ATTENTION"))
                recommended_operator_action = str(
                    ovs.get("recommended_operator_action", "Review operator diagnostics.")
                )
                headline = f"Operator attention required: {primary_reason_code}."
            else:
                status_value = "OK"
                operator_priority = "NORMAL"
                primary_reason_code = "OK"
                recommended_operator_action = "No immediate operator action required."
                headline = str(ovs.get("headline") or "System status is stable.")

            blockers = rog.get("blockers") or []
            if not isinstance(blockers, list):
                blockers = []
            blocker_codes = [
                str(item.get("code"))
                for item in blockers
                if isinstance(item, dict) and item.get("code")
            ]

            actions = rog.get("actions") or []
            if not isinstance(actions, list):
                actions = []

            action_previews: list[str] = []
            for item in actions[:3]:
                if not isinstance(item, dict):
                    action_previews.append(str(item))
                    continue
                code = str(item.get("code") or "UNKNOWN")
                if code in {"CREATE_CONFIRM", "CREATE_CONFIRM_FILE"}:
                    action_previews.append(f"{code}:{str(item.get('path') or '-')}")
                elif code == "SET_ENV":
                    action_previews.append(f"SET_ENV:{str(item.get('key') or '-')}")
                elif code == "CHECK_POLICY":
                    action_previews.append(f"CHECK_POLICY:{str(item.get('reason_code') or '-')}")
                else:
                    action_previews.append(code)

            confirm = rog.get("confirm") or {}
            if not isinstance(confirm, dict):
                confirm = {}
            confirm_status = str(confirm.get("status", "EMPTY"))

            workflow_intent_id = str(
                rea.get("intent_id")
                or rog.get("intent_id")
                or ric.get("intent_id")
                or "-"
            )
            workflow_execution_status = str(rea.get("status") or "NONE")

            steps = ric.get("steps") or []
            if not isinstance(steps, list):
                steps = []
            workflow_last_step_type = "-"
            if steps:
                last_step = steps[-1]
                if isinstance(last_step, dict) and last_step.get("type"):
                    workflow_last_step_type = str(last_step.get("type"))

            workflow_checkpoint = str(row.get("status") or "")
            workflow_next_action = str(row.get("next_action") or "")
            if workflow_checkpoint == "EXECUTION_DECIDED":
                workflow_status = "EXECUTION"
                workflow_stage = "EXECUTION"
            elif workflow_checkpoint == "WAIT_CONFIRM":
                workflow_status = "BLOCKED"
                workflow_stage = "CONFIRM"
            elif workflow_checkpoint in {"WAIT_OPERATOR_GATE", "WAIT_RISK_GATE"}:
                workflow_status = "BLOCKED"
                workflow_stage = "GATE"
            elif workflow_checkpoint == "READY":
                workflow_status = "READY"
                workflow_stage = "GATE"
            elif workflow_checkpoint == "IDLE":
                workflow_status = "IDLE"
                workflow_stage = "NONE"
            elif workflow_execution_status not in {"", "NONE"}:
                workflow_status = "EXECUTION"
                workflow_stage = "EXECUTION"
                workflow_checkpoint = "EXECUTION_DECIDED"
            elif confirm_status == "NEED_CONFIRM" or "CONFIRM_MISSING" in blocker_codes:
                workflow_status = "BLOCKED"
                workflow_stage = "CONFIRM"
                workflow_checkpoint = "WAIT_CONFIRM"
            elif blocker_codes:
                workflow_status = "BLOCKED"
                workflow_stage = "GATE"
                workflow_checkpoint = "WAIT_OPERATOR_GATE"
            elif bool(rog.get("ready", False)) and workflow_intent_id != "-":
                workflow_status = "READY"
                workflow_stage = "GATE"
                workflow_checkpoint = "READY"
            elif workflow_intent_id != "-" or steps:
                workflow_status = "INTENT_ACTIVE"
                workflow_stage = "INTENT"
                workflow_checkpoint = "INTENT_ACTIVE"
            else:
                workflow_status = "IDLE"
                workflow_stage = "NONE"
                workflow_checkpoint = "IDLE"

            workflow_ready_for_execution = workflow_checkpoint == "READY"
            if not workflow_next_action:
                if workflow_checkpoint == "WAIT_CONFIRM":
                    workflow_next_action = "Create the manual confirm artifact for the active REAL intent before execution can proceed."
                elif workflow_checkpoint in {"WAIT_OPERATOR_GATE", "WAIT_RISK_GATE"}:
                    workflow_next_action = "Resolve REAL workflow blockers before execution can proceed."
                elif workflow_checkpoint == "READY":
                    workflow_next_action = "Operator workflow is ready for an execution attempt under current skeleton gates."
                elif workflow_checkpoint == "EXECUTION_DECIDED":
                    workflow_next_action = "Inspect execution decision and reason code before any retry or re-arm action."
                else:
                    workflow_next_action = "No active REAL intent is present."

            if ra_status in {"MISMATCH", "ATTENTION"}:
                behavior_checkpoint = "REPLAY_DRIFT"
                behavior_requires_attention = True
            elif ec_status == "ATTENTION":
                behavior_checkpoint = "EXPLAIN_DRIFT"
                behavior_requires_attention = True
            elif workflow_execution_status not in {"", "NONE"} and workflow_checkpoint != "EXECUTION_DECIDED":
                behavior_checkpoint = "EXECUTION_PATH_DRIFT"
                behavior_requires_attention = True
            else:
                behavior_checkpoint = "STABLE"
                behavior_requires_attention = False

            behavior_summary = (
                f"status={'ATTENTION' if behavior_requires_attention else 'STABLE'} "
                f"checkpoint={behavior_checkpoint} replay_status={ra_status} "
                f"explain_consistency={ec_status} workflow_checkpoint={workflow_checkpoint} "
                f"execution_status={workflow_execution_status}"
            )

            requires_attention = status_value == "ATTENTION" or behavior_requires_attention
            summary = (
                f"status={status_value} priority={operator_priority} focus={focus_area} "
                f"replay_status={ra_status} incident_active={'yes' if incident_active else 'no'} "
                f"explain_consistency={ec_status} timeline_items={timeline_items} "
                f"workflow={workflow_status}/{workflow_stage}"
            )

            out["operator_explain_summary"] = {
                "version": 1,
                "status": status_value,
                "operator_priority": operator_priority,
                "requires_attention": requires_attention,
                "headline": headline,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "workflow_status": workflow_status,
                "workflow_stage": workflow_stage,
                "workflow_intent_id": workflow_intent_id,
                "workflow_execution_status": workflow_execution_status,
                "workflow_last_step_type": workflow_last_step_type,
                "workflow_blockers": blocker_codes,
                "workflow_actions_preview": action_previews,
                "workflow_checkpoint": workflow_checkpoint,
                "workflow_ready_for_execution": workflow_ready_for_execution,
                "workflow_next_action": workflow_next_action,
                "behavior_checkpoint": behavior_checkpoint,
                "behavior_requires_attention": behavior_requires_attention,
                "behavior_summary": behavior_summary,
                "sources": [
                    "operator_status_overview",
                    "replay_analysis",
                    "incident_mode",
                    "incident_timeline",
                    "explain_consistency",
                    "real_operator_gate",
                    "real_risk_execution_gate",
                    "real_operator_workflow",
                    "real_behavior_change_control",
                    "real_intent_chain",
                    "real_execution_attempt",
                ],
            }
            return out

        def _with_behavior_change_control(status: dict) -> dict:
            """
            0.9.5: behavior change control surface (derived; read-only).

            Contract:
              real_behavior_change_control: {
                version: int,
                status: STABLE | ATTENTION,
                checkpoint: STABLE | REPLAY_DRIFT | EXPLAIN_DRIFT | EXECUTION_PATH_DRIFT,
                requires_attention: bool,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            ra = out.get("replay_analysis") or {}
            if not isinstance(ra, dict):
                ra = {}

            ec = out.get("explain_consistency") or {}
            if not isinstance(ec, dict):
                ec = {}

            row = out.get("real_operator_workflow") or {}
            if not isinstance(row, dict):
                row = {}

            rea = out.get("real_execution_attempt") or {}
            if not isinstance(rea, dict):
                rea = {}

            replay_status = str(ra.get("status") or "UNAVAILABLE")
            explain_status = str(ec.get("status") or "CONSISTENT")
            workflow_checkpoint = str(row.get("status") or "IDLE")
            execution_status = str(rea.get("status") or "NONE")

            if replay_status in {"MISMATCH", "ATTENTION"}:
                status_value = "ATTENTION"
                checkpoint = "REPLAY_DRIFT"
                primary_reason_code = str(ra.get("primary_reason_code") or "REPLAY_BEHAVIOR_DRIFT")
                recommended_operator_action = str(
                    ra.get("recommended_operator_action")
                    or "Inspect replay compare diffs before trusting current behavioral parity."
                )
            elif explain_status == "ATTENTION":
                status_value = "ATTENTION"
                checkpoint = "EXPLAIN_DRIFT"
                primary_reason_code = str(ec.get("primary_reason_code") or "EXPLAIN_BEHAVIOR_DRIFT")
                recommended_operator_action = str(
                    ec.get("recommended_operator_action")
                    or "Review explain consistency before trusting behavioral diagnostics."
                )
            elif execution_status not in {"", "NONE"} and workflow_checkpoint != "EXECUTION_DECIDED":
                status_value = "ATTENTION"
                checkpoint = "EXECUTION_PATH_DRIFT"
                primary_reason_code = "EXECUTION_PATH_DRIFT"
                recommended_operator_action = (
                    "Review REAL execution attempt artifacts because execution status changed outside the expected workflow checkpoint."
                )
            else:
                status_value = "STABLE"
                checkpoint = "STABLE"
                primary_reason_code = "OK"
                recommended_operator_action = "Behavioral diagnostics are stable under the current replay/explain surfaces."

            requires_attention = status_value == "ATTENTION"
            summary = (
                f"status={status_value} checkpoint={checkpoint} replay_status={replay_status} "
                f"explain_consistency={explain_status} workflow_checkpoint={workflow_checkpoint} "
                f"execution_status={execution_status}"
            )

            out["real_behavior_change_control"] = {
                "version": 1,
                "status": status_value,
                "checkpoint": checkpoint,
                "requires_attention": requires_attention,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": [
                    "replay_analysis",
                    "explain_consistency",
                    "real_operator_workflow",
                    "real_execution_attempt",
                ],
            }
            return out

        def _with_invariant_validation(status: dict) -> dict:
            """
            0.9.2: invariant validation surface (derived; read-only).

            Contract:
              invariant_validation: {
                version: int,
                status: OK | ATTENTION | BLOCKED,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                issue_count: int,
                violations: list[str],
                invariants_checked: list[str],
              }
            """
            out = dict(status)

            violations: list[str] = []

            snapshot_artifact_status = str(out.get("snapshot_artifact_status") or "")
            if snapshot_artifact_status == "INCOMPATIBLE":
                reject = str(out.get("snapshot_reject_reason") or "").strip()
                if not reject:
                    violations.append("SNAPSHOT_INCOMPATIBLE_WITHOUT_REASON")

            state_artifact_status = str(out.get("state_artifact_status") or "")
            if state_artifact_status == "INCOMPATIBLE":
                reject = str(out.get("state_reject_reason") or "").strip()
                if not reject:
                    violations.append("STATE_INCOMPATIBLE_WITHOUT_REASON")

            last_event = out.get("last_event") or {}
            if isinstance(last_event, dict) and last_event:
                reason_code = str(last_event.get("reason_code") or "").strip()
                if not reason_code:
                    violations.append("LAST_EVENT_WITHOUT_REASON_CODE")

            notification_history = out.get("notification_history") or []
            if not isinstance(notification_history, list):
                notification_history = []
            if any(isinstance(item, dict) and not str(item.get("code") or "").strip() for item in notification_history):
                violations.append("NOTIFICATION_WITHOUT_CODE")

            activity = out.get("activity_feed_surface") or {}
            if not isinstance(activity, dict):
                activity = {}
            activity_items = activity.get("items") or []
            if not isinstance(activity_items, list):
                activity_items = []
            if any(isinstance(item, dict) and not str(item.get("reason_code") or "").strip() for item in activity_items):
                violations.append("ACTIVITY_ITEM_WITHOUT_REASON_CODE")

            invariants_checked = [
                "SNAPSHOT_INCOMPATIBLE_REQUIRES_REASON",
                "STATE_INCOMPATIBLE_REQUIRES_REASON",
                "LAST_EVENT_REQUIRES_REASON_CODE",
                "NOTIFICATION_REQUIRES_CODE",
                "ACTIVITY_ITEM_REQUIRES_REASON_CODE",
            ]

            violations = list(dict.fromkeys([str(x) for x in violations if isinstance(x, str) and x]))

            status_value = "OK"
            primary_reason_code = "OK"
            recommended_operator_action = "Invariant validation passed."
            if violations:
                hard_violations = {
                    "SNAPSHOT_INCOMPATIBLE_WITHOUT_REASON",
                    "STATE_INCOMPATIBLE_WITHOUT_REASON",
                }
                if any(v in hard_violations for v in violations):
                    status_value = "BLOCKED"
                    primary_reason_code = violations[0]
                    recommended_operator_action = (
                        "Restore explicit artifact rejection reasons before trusting runtime diagnostics."
                    )
                else:
                    status_value = "ATTENTION"
                    primary_reason_code = violations[0]
                    recommended_operator_action = (
                        "Restore explicit reason/code fields before trusting operator diagnostics."
                    )

            summary = (
                f"status={status_value} issues={len(violations)} "
                f"violations={','.join(violations) or '-'}"
            )

            out["invariant_validation"] = {
                "version": 1,
                "status": status_value,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "issue_count": int(len(violations)),
                "violations": violations,
                "invariants_checked": invariants_checked,
            }
            return out

        def _with_explain_readiness(status: dict) -> dict:
            """
            0.8.19: explain readiness surface (derived; read-only).

            Contract:
              explain_readiness: {
                version: int,
                status: READY | ATTENTION,
                ready: bool,
                coverage_ratio: str,
                missing_surfaces: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                surfaces_checked: list[str],
              }
            """
            out = dict(status)

            surfaces_checked = [
                "safe_mode_explain",
                "cold_start_diagnostics",
                "incident_replay_readiness",
                "operator_status_overview",
                "replay_analysis",
                "incident_mode",
                "incident_timeline",
                "explain_consistency",
                "operator_explain_summary",
                "invariant_validation",
            ]

            missing_surfaces: list[str] = []
            for name in surfaces_checked:
                value = out.get(name)
                if not isinstance(value, dict) or not value:
                    missing_surfaces.append(name)

            ready = len(missing_surfaces) == 0
            present_count = len(surfaces_checked) - len(missing_surfaces)
            coverage_ratio = f"{present_count}/{len(surfaces_checked)}"

            ec = out.get("explain_consistency") or {}
            if not isinstance(ec, dict):
                ec = {}

            oes = out.get("operator_explain_summary") or {}
            if not isinstance(oes, dict):
                oes = {}

            if not ready:
                status_value = "ATTENTION"
                primary_reason_code = "MISSING_EXPLAIN_SURFACES"
                recommended_operator_action = (
                    "Explain layer is incomplete; inspect missing surfaces before trusting operator UX."
                )
            elif str(ec.get("status", "CONSISTENT")) == "ATTENTION":
                status_value = "ATTENTION"
                primary_reason_code = str(ec.get("primary_reason_code", "EXPLAIN_INCONSISTENT"))
                recommended_operator_action = str(
                    ec.get(
                        "recommended_operator_action",
                        "Review explain surfaces for consistency before trusting operator diagnostics.",
                    )
                )
            elif bool(oes.get("requires_attention", False)):
                status_value = "ATTENTION"
                primary_reason_code = str(oes.get("primary_reason_code", "OPERATOR_ATTENTION"))
                recommended_operator_action = str(
                    oes.get("recommended_operator_action", "Review operator-facing explain summary.")
                )
            else:
                status_value = "READY"
                primary_reason_code = "OK"
                recommended_operator_action = "Explain layer is ready for operator use."

            summary = (
                f"status={status_value} ready={'yes' if ready else 'no'} coverage={coverage_ratio} "
                f"missing={len(missing_surfaces)} consistency={str(ec.get('status', 'CONSISTENT'))} "
                f"operator_summary={str(oes.get('status', 'OK'))}"
            )

            out["explain_readiness"] = {
                "version": 1,
                "status": status_value,
                "ready": ready,
                "coverage_ratio": coverage_ratio,
                "missing_surfaces": missing_surfaces,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "surfaces_checked": surfaces_checked,
            }
            return out

        def _with_explain_completeness(status: dict) -> dict:
            """
            0.8.20: explain completeness surface (derived; read-only).

            Contract:
              explain_completeness: {
                version: int,
                status: COMPLETE | ATTENTION,
                coverage_ratio: str,
                missing_dimensions: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                dimensions_checked: list[str],
              }
            """
            out = dict(status)

            dimensions_checked = [
                "signal_reason",
                "strategy_selection_reason",
                "risk_denial_reason",
                "position_sizing_reason",
                "policy_gate_reason",
            ]

            sim_tail = out.get("sim_strategy_tail") or []
            if not isinstance(sim_tail, list):
                sim_tail = []

            last_sim = sim_tail[-1] if sim_tail and isinstance(sim_tail[-1], dict) else {}
            if not isinstance(last_sim, dict):
                last_sim = {}

            last_payload = last_sim.get("payload") or {}
            if not isinstance(last_payload, dict):
                last_payload = {}

            proposal_payload = last_payload.get("proposal_payload") or {}
            if not isinstance(proposal_payload, dict):
                proposal_payload = {}

            risk_precheck = out.get("risk_precheck") or {}
            if not isinstance(risk_precheck, dict):
                risk_precheck = {}

            risk_precheck_validation = out.get("risk_precheck_validation") or {}
            if not isinstance(risk_precheck_validation, dict):
                risk_precheck_validation = {}

            policy_last = out.get("policy_last_decision") or {}
            if not isinstance(policy_last, dict):
                policy_last = {}

            policy_registry = out.get("policy_reason_registry") or {}
            if not isinstance(policy_registry, dict):
                policy_registry = {}

            policy_codes = policy_registry.get("codes") or {}
            if not isinstance(policy_codes, dict):
                policy_codes = {}

            explain_readiness = out.get("explain_readiness") or {}
            if not isinstance(explain_readiness, dict):
                explain_readiness = {}

            dimension_presence = {
                "signal_reason": isinstance(last_sim.get("reason_code"), str) and bool(str(last_sim.get("reason_code")).strip()),
                "strategy_selection_reason": (
                    isinstance(last_payload.get("strategy_id"), str)
                    and bool(str(last_payload.get("strategy_id")).strip())
                    and isinstance(last_payload.get("action"), str)
                    and bool(str(last_payload.get("action")).strip())
                ),
                "risk_denial_reason": (
                    isinstance(risk_precheck.get("violations"), list)
                    and isinstance(risk_precheck_validation.get("ok"), bool)
                    and isinstance(out.get("risk_precheck_severity"), str)
                    and bool(str(out.get("risk_precheck_severity")).strip())
                ),
                "position_sizing_reason": "qty" in proposal_payload,
                "policy_gate_reason": (
                    isinstance(policy_last.get("decision"), str)
                    and bool(str(policy_last.get("decision")).strip())
                    and isinstance(policy_last.get("reason_code"), str)
                    and bool(str(policy_last.get("reason_code")).strip())
                    and str(policy_last.get("reason_code")) in policy_codes
                ),
            }

            missing_dimensions = [name for name in dimensions_checked if not bool(dimension_presence.get(name, False))]
            present_count = len(dimensions_checked) - len(missing_dimensions)
            coverage_ratio = f"{present_count}/{len(dimensions_checked)}"

            readiness_status = str(explain_readiness.get("status", "ATTENTION"))
            if readiness_status != "READY":
                status_value = "ATTENTION"
                primary_reason_code = str(explain_readiness.get("primary_reason_code", "EXPLAIN_NOT_READY"))
                recommended_operator_action = str(
                    explain_readiness.get(
                        "recommended_operator_action",
                        "Explain layer is not ready; resolve readiness gaps before reviewing completeness.",
                    )
                )
            elif missing_dimensions:
                status_value = "ATTENTION"
                primary_reason_code = "EXPLAIN_DIMENSIONS_MISSING"
                recommended_operator_action = (
                    "Review missing explain dimensions before trusting operator-facing explain completeness."
                )
            else:
                status_value = "COMPLETE"
                primary_reason_code = "OK"
                recommended_operator_action = "Explain dimensions are complete for operator review."

            summary = (
                f"status={status_value} coverage={coverage_ratio} missing={len(missing_dimensions)} "
                f"readiness={readiness_status} last_signal_reason={str(last_sim.get('reason_code', 'n/a'))}"
            )

            out["explain_completeness"] = {
                "version": 1,
                "status": status_value,
                "coverage_ratio": coverage_ratio,
                "missing_dimensions": missing_dimensions,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "dimensions_checked": dimensions_checked,
            }
            return out

        def _with_explain_source_matrix(status: dict) -> dict:
            """
            0.8.21: explain source matrix surface (derived; read-only).

            Contract:
              explain_source_matrix: {
                version: int,
                status: COMPLETE | ATTENTION,
                coverage_ratio: str,
                missing_sources: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
                source_statuses: dict[str, str],
              }
            """
            out = dict(status)

            sources_checked = [
                "safe_mode_explain",
                "cold_start_diagnostics",
                "incident_replay_readiness",
                "operator_status_overview",
                "replay_analysis",
                "incident_mode",
                "incident_timeline",
                "explain_consistency",
                "operator_explain_summary",
                "explain_readiness",
                "explain_completeness",
            ]

            source_statuses: dict[str, str] = {}
            missing_sources: list[str] = []

            for name in sources_checked:
                payload = out.get(name)
                if isinstance(payload, dict):
                    source_statuses[name] = str(payload.get("status", "UNKNOWN"))
                else:
                    source_statuses[name] = "MISSING"
                    missing_sources.append(name)

            present_count = len(sources_checked) - len(missing_sources)
            coverage_ratio = f"{present_count}/{len(sources_checked)}"

            explain_readiness = out.get("explain_readiness") or {}
            if not isinstance(explain_readiness, dict):
                explain_readiness = {}

            explain_completeness = out.get("explain_completeness") or {}
            if not isinstance(explain_completeness, dict):
                explain_completeness = {}

            readiness_status = str(explain_readiness.get("status", "ATTENTION"))
            completeness_status = str(explain_completeness.get("status", "ATTENTION"))

            if missing_sources:
                status_value = "ATTENTION"
                primary_reason_code = "MISSING_EXPLAIN_SOURCES"
                recommended_operator_action = (
                    "Inspect missing explain source surfaces before trusting operator-facing explain diagnostics."
                )
            elif readiness_status != "READY":
                status_value = "ATTENTION"
                primary_reason_code = str(explain_readiness.get("primary_reason_code", "EXPLAIN_NOT_READY"))
                recommended_operator_action = str(
                    explain_readiness.get(
                        "recommended_operator_action",
                        "Explain readiness is degraded; inspect source surfaces before trusting operator diagnostics.",
                    )
                )
            elif completeness_status != "COMPLETE":
                status_value = "ATTENTION"
                primary_reason_code = str(
                    explain_completeness.get("primary_reason_code", "EXPLAIN_INCOMPLETE")
                )
                recommended_operator_action = str(
                    explain_completeness.get(
                        "recommended_operator_action",
                        "Explain completeness is degraded; inspect missing explain dimensions.",
                    )
                )
            else:
                status_value = "COMPLETE"
                primary_reason_code = "OK"
                recommended_operator_action = "Explain source surfaces are complete for operator review."

            summary = (
                f"status={status_value} coverage={coverage_ratio} missing={len(missing_sources)} "
                f"readiness={readiness_status} completeness={completeness_status}"
            )

            out["explain_source_matrix"] = {
                "version": 1,
                "status": status_value,
                "coverage_ratio": coverage_ratio,
                "missing_sources": missing_sources,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": sources_checked,
                "source_statuses": source_statuses,
            }
            return out

        def _with_explain_reason_registry_coverage(status: dict) -> dict:
            """
            0.8.22: explain reason registry coverage surface (derived; read-only).

            Contract:
              explain_reason_registry_coverage: {
                version: int,
                status: COMPLETE | ATTENTION,
                coverage_ratio: str,
                missing_reason_codes: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                reason_codes_checked: list[str],
                covered_reason_codes: list[str],
              }
            """
            out = dict(status)

            policy_registry = out.get("policy_reason_registry") or {}
            if not isinstance(policy_registry, dict):
                policy_registry = {}
            policy_codes = policy_registry.get("codes") or {}
            if not isinstance(policy_codes, dict):
                policy_codes = {}

            reason_codes_checked: list[str] = []

            def _collect_reason_code(value: object) -> None:
                if isinstance(value, str):
                    v = value.strip()
                    if v and v not in reason_codes_checked:
                        reason_codes_checked.append(v)

            policy_last = out.get("policy_last_decision") or {}
            if isinstance(policy_last, dict):
                _collect_reason_code(policy_last.get("reason_code"))

            safe_mode_explain = out.get("safe_mode_explain") or {}
            if isinstance(safe_mode_explain, dict):
                _collect_reason_code(safe_mode_explain.get("primary_reason_code"))

            operator_explain_summary = out.get("operator_explain_summary") or {}
            if isinstance(operator_explain_summary, dict):
                _collect_reason_code(operator_explain_summary.get("primary_reason_code"))

            explain_readiness = out.get("explain_readiness") or {}
            if isinstance(explain_readiness, dict):
                _collect_reason_code(explain_readiness.get("primary_reason_code"))

            explain_completeness = out.get("explain_completeness") or {}
            if isinstance(explain_completeness, dict):
                _collect_reason_code(explain_completeness.get("primary_reason_code"))

            explain_source_matrix = out.get("explain_source_matrix") or {}
            if isinstance(explain_source_matrix, dict):
                _collect_reason_code(explain_source_matrix.get("primary_reason_code"))

            sim_tail = out.get("sim_strategy_tail") or []
            if isinstance(sim_tail, list):
                for item in sim_tail:
                    if isinstance(item, dict):
                        _collect_reason_code(item.get("reason_code"))

            risk_precheck = out.get("risk_precheck") or {}
            if isinstance(risk_precheck, dict):
                violations = risk_precheck.get("violations") or []
                if isinstance(violations, list):
                    for violation in violations:
                        if isinstance(violation, dict):
                            _collect_reason_code(violation.get("reason_code"))

            covered_reason_codes = [code for code in reason_codes_checked if code in policy_codes]
            missing_reason_codes = [code for code in reason_codes_checked if code not in policy_codes]

            coverage_ratio = f"{len(covered_reason_codes)}/{len(reason_codes_checked) if reason_codes_checked else 0}"

            if missing_reason_codes:
                status_value = "ATTENTION"
                primary_reason_code = "EXPLAIN_REASON_REGISTRY_GAPS"
                recommended_operator_action = (
                    "Register missing explain-facing reason codes before trusting full operator diagnostics."
                )
            else:
                status_value = "COMPLETE"
                primary_reason_code = "OK"
                recommended_operator_action = (
                    "Explain-facing reason codes are covered by the available reason registry surfaces."
                )

            summary = (
                f"status={status_value} coverage={coverage_ratio} "
                f"checked={len(reason_codes_checked)} missing={len(missing_reason_codes)}"
            )

            out["explain_reason_registry_coverage"] = {
                "version": 1,
                "status": status_value,
                "coverage_ratio": coverage_ratio,
                "missing_reason_codes": missing_reason_codes,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "reason_codes_checked": reason_codes_checked,
                "covered_reason_codes": covered_reason_codes,
            }
            return out

        def _with_explain_freshness(status: dict, *, snapshot_ts_utc: str) -> dict:
            """
            0.8.23: explain freshness surface (derived; read-only).

            Contract:
              explain_freshness: {
                version: int,
                status: FRESH | STALE | ATTENTION,
                snapshot_age_sec: int | None,
                snapshot_age_bucket: FRESH | STALE | UNKNOWN,
                latest_signal_age_sec: int | None,
                latest_signal_age_bucket: FRESH | STALE | UNKNOWN,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            from datetime import datetime

            snapshot_age_sec = out.get("snapshot_age_sec")
            snapshot_age_bucket = str(out.get("snapshot_age_bucket", "UNKNOWN"))

            readiness = out.get("explain_readiness") or {}
            if not isinstance(readiness, dict):
                readiness = {}

            sim_tail = out.get("sim_strategy_tail") or []
            if not isinstance(sim_tail, list):
                sim_tail = []

            latest_signal = sim_tail[-1] if sim_tail and isinstance(sim_tail[-1], dict) else {}
            if not isinstance(latest_signal, dict):
                latest_signal = {}

            now_s = out.get("now_utc")
            latest_signal_ts = latest_signal.get("ts_utc")

            signal_threshold_sec = 30
            latest_signal_age_sec = None

            try:
                now_dt = datetime.fromisoformat(str(now_s)) if isinstance(now_s, str) and now_s else None
                signal_dt = (
                    datetime.fromisoformat(str(latest_signal_ts))
                    if isinstance(latest_signal_ts, str) and latest_signal_ts
                    else None
                )
                if now_dt is not None and signal_dt is not None:
                    delta = (now_dt - signal_dt).total_seconds()
                    latest_signal_age_sec = int(delta) if delta >= 0 else 0
            except Exception:
                latest_signal_age_sec = None

            if isinstance(latest_signal_age_sec, int):
                latest_signal_age_bucket = (
                    "FRESH" if int(latest_signal_age_sec) <= int(signal_threshold_sec) else "STALE"
                )
            else:
                latest_signal_age_bucket = "UNKNOWN"

            readiness_status = str(readiness.get("status", "ATTENTION"))

            sources_checked = [
                "snapshot_age_bucket",
                "snapshot_age_sec",
                "sim_strategy_tail",
                "explain_readiness",
                "snapshot_ts_utc",
            ]

            if readiness_status != "READY":
                status_value = "ATTENTION"
                primary_reason_code = str(readiness.get("primary_reason_code", "EXPLAIN_NOT_READY"))
                recommended_operator_action = str(
                    readiness.get(
                        "recommended_operator_action",
                        "Explain layer is not ready; inspect freshness only after readiness is restored.",
                    )
                )
            elif snapshot_age_bucket == "STALE":
                status_value = "STALE"
                primary_reason_code = "SNAPSHOT_STALE"
                recommended_operator_action = "Refresh snapshot before trusting operator-facing explain diagnostics."
            elif latest_signal_age_bucket == "STALE":
                status_value = "STALE"
                primary_reason_code = "EXPLAIN_SIGNAL_STALE"
                recommended_operator_action = "Review latest explain-driving signal recency before trusting explain freshness."
            elif snapshot_age_bucket == "UNKNOWN":
                status_value = "ATTENTION"
                primary_reason_code = "EXPLAIN_FRESHNESS_UNKNOWN"
                recommended_operator_action = "Inspect timestamp availability for snapshot freshness diagnostics."
            else:
                status_value = "FRESH"
                primary_reason_code = "OK"
                recommended_operator_action = "Explain freshness is acceptable for operator review."

            summary = (
                f"status={status_value} snapshot_age={snapshot_age_sec} snapshot_bucket={snapshot_age_bucket} "
                f"latest_signal_age={latest_signal_age_sec} latest_signal_bucket={latest_signal_age_bucket} "
                f"readiness={readiness_status}"
            )

            out["explain_freshness"] = {
                "version": 1,
                "status": status_value,
                "snapshot_age_sec": snapshot_age_sec if isinstance(snapshot_age_sec, int) else None,
                "snapshot_age_bucket": snapshot_age_bucket,
                "latest_signal_age_sec": latest_signal_age_sec,
                "latest_signal_age_bucket": latest_signal_age_bucket,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": sources_checked,
            }
            return out

        def _with_market_chart_surface(status: dict, *, limit: int = 12) -> dict:
            """
            0.8.31: market chart surface (derived; read-only).

            Contract:
              market_chart_surface: {
                version: int,
                status: EMPTY | PARTIAL | READY,
                symbol: str | None,
                timeframe: str | None,
                latest_price: float | None,
                latest_close: float | None,
                trend: UP | DOWN | FLAT | UNKNOWN,
                points_count: int,
                points: list[dict],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            lim = int(limit) if int(limit) > 0 else 12
            evs = list(self._services.storage.iter_events(limit=max(50, lim * 4)))

            points: list[dict] = []
            for ev in evs:
                if str(getattr(ev, "type", "")) != EventType.SIM_OBSERVATION.value:
                    continue
                payload = dict(getattr(ev, "payload", {}) or {})
                point: dict[str, object] = {
                    "ts_utc": str(getattr(ev, "ts_utc", "") or ""),
                }

                symbol = payload.get("symbol")
                if isinstance(symbol, str) and symbol.strip():
                    point["symbol"] = symbol.strip()

                price = payload.get("price")
                if isinstance(price, (int, float)):
                    point["price"] = float(price)

                ohlc = payload.get("ohlc")
                if isinstance(ohlc, dict) and ohlc:
                    point["ohlc"] = dict(ohlc)
                    tf = ohlc.get("tf")
                    if isinstance(tf, str) and tf.strip():
                        point["timeframe"] = tf.strip()
                    close = ohlc.get("close")
                    if isinstance(close, (int, float)):
                        point["close"] = float(close)

                if "close" not in point and isinstance(price, (int, float)):
                    point["close"] = float(price)

                points.append(point)

            if lim < 1:
                lim = 1
            points = points[-lim:]

            closes: list[float] = []
            for pt in points:
                close = pt.get("close")
                if isinstance(close, (int, float)):
                    closes.append(float(close))

            latest = points[-1] if points else {}
            latest_symbol = latest.get("symbol") if isinstance(latest.get("symbol"), str) else None
            timeframe = latest.get("timeframe") if isinstance(latest.get("timeframe"), str) else None
            latest_price = latest.get("price") if isinstance(latest.get("price"), float) else None
            latest_close = latest.get("close") if isinstance(latest.get("close"), float) else None

            if len(closes) >= 2:
                first_close = float(closes[0])
                last_close = float(closes[-1])
                if last_close > first_close:
                    trend = "UP"
                elif last_close < first_close:
                    trend = "DOWN"
                else:
                    trend = "FLAT"
            elif len(closes) == 1:
                trend = "FLAT"
            else:
                trend = "UNKNOWN"

            if not points:
                status_value = "EMPTY"
                primary_reason_code = "NO_MARKET_OBSERVATION"
                recommended_operator_action = "Wait for SIM_OBSERVATION events before trusting Market chart diagnostics."
            elif any(isinstance(pt.get("ohlc"), dict) and pt.get("ohlc") for pt in points):
                status_value = "READY"
                primary_reason_code = "OK"
                recommended_operator_action = "Market chart surface is ready for operator review."
            else:
                status_value = "PARTIAL"
                primary_reason_code = "MARKET_OHLC_PARTIAL"
                recommended_operator_action = "OHLC candles are partial; review latest price-only observations carefully."

            summary = (
                f"status={status_value} symbol={latest_symbol or 'n/a'} tf={timeframe or 'n/a'} "
                f"points={len(points)} trend={trend} latest_close={latest_close}"
            )

            out["market_chart_surface"] = {
                "version": 1,
                "status": status_value,
                "symbol": latest_symbol,
                "timeframe": timeframe,
                "latest_price": latest_price,
                "latest_close": latest_close,
                "trend": trend,
                "points_count": len(points),
                "points": points,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": ["events.jsonl", "SIM_OBSERVATION"],
            }
            return out

        def _with_sim_paper_trading_surfaces(
            status: dict,
            *,
            position_limit: int = 8,
            trade_limit: int = 8,
        ) -> dict:
            """
            0.8.32: SIM paper-trading observability surfaces (derived; read-only).

            Contract:
              sim_positions_surface: {
                version: int,
                status: EMPTY | PARTIAL | READY,
                open_positions_count: int,
                gross_exposure: float,
                positions: list[dict],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }

              sim_trades_surface: {
                version: int,
                status: EMPTY | PARTIAL | READY,
                trades_count: int,
                recent_trades: list[dict],
                realized_pnl_closed_total: float,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }

              sim_portfolio_surface: {
                version: int,
                status: EMPTY | PARTIAL | READY,
                open_positions_count: int,
                closed_trades_count: int,
                executions_count: int,
                gross_exposure: float,
                realized_pnl_closed_total: float,
                symbols_seen: list[str],
                warnings: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            pos_lim = int(position_limit) if int(position_limit) > 0 else 8
            tr_lim = int(trade_limit) if int(trade_limit) > 0 else 8
            evs = list(self._services.storage.iter_events(limit=max(200, pos_lim * 16, tr_lim * 24)))

            sim_events: list[Event] = []
            for ev in evs:
                typ = str(getattr(ev, "type", "") or "")
                if typ in {
                    EventType.SIM_ORDER.value,
                    EventType.SIM_EXECUTION.value,
                    EventType.SIM_POSITION.value,
                }:
                    sim_events.append(ev)

            active_positions: dict[str, dict] = {}
            open_sessions: dict[str, dict] = {}
            session_cashflow: dict[str, float] = {}
            trades: list[dict] = []
            symbols_seen: set[str] = set()
            warnings: list[str] = []
            executions_count = 0

            for idx, ev in enumerate(sim_events):
                payload = dict(getattr(ev, "payload", {}) or {})
                symbol_raw = payload.get("symbol")
                symbol = symbol_raw.strip() if isinstance(symbol_raw, str) and symbol_raw.strip() else None
                if symbol is not None:
                    symbols_seen.add(symbol)

                if ev.type == EventType.SIM_EXECUTION.value:
                    executions_count += 1
                    side = payload.get("side")
                    try:
                        qty = float(payload.get("qty") or 0.0)
                        price = float(payload.get("price") or 0.0)
                    except Exception:
                        warnings.append("SIM_EXECUTION_BAD_QTY_PRICE")
                        qty = 0.0
                        price = 0.0

                    if side not in {"BUY", "SELL"}:
                        warnings.append("SIM_EXECUTION_BAD_SIDE")
                    elif qty <= 0 or price <= 0:
                        warnings.append("SIM_EXECUTION_NON_POSITIVE")
                    elif symbol is not None:
                        if symbol not in session_cashflow:
                            session_cashflow[symbol] = 0.0
                        if side == "BUY":
                            session_cashflow[symbol] = float(session_cashflow.get(symbol, 0.0)) - (qty * price)
                        else:
                            session_cashflow[symbol] = float(session_cashflow.get(symbol, 0.0)) + (qty * price)

                if ev.type != EventType.SIM_POSITION.value or symbol is None:
                    continue

                state = payload.get("state")
                try:
                    qty = float(payload.get("qty") or 0.0)
                    avg_price = float(payload.get("avg_price") or 0.0)
                except Exception:
                    warnings.append("SIM_POSITION_BAD_QTY_PRICE")
                    qty = 0.0
                    avg_price = 0.0

                if state == "OPEN":
                    active_positions[symbol] = {
                        "position_id": payload.get("position_id"),
                        "symbol": symbol,
                        "state": "OPEN",
                        "qty": float(qty),
                        "avg_price": float(avg_price),
                        "gross_exposure": float(qty * avg_price),
                        "ts_position_utc": str(payload.get("ts_position_utc") or getattr(ev, "ts_utc", "") or ""),
                    }
                    if symbol not in open_sessions:
                        open_sessions[symbol] = {
                            "start_index": int(idx),
                            "ts_start_utc": str(getattr(ev, "ts_utc", "") or ""),
                        }
                        session_cashflow.setdefault(symbol, 0.0)

                elif state == "CLOSED":
                    active_positions.pop(symbol, None)
                    opened = open_sessions.pop(symbol, None)
                    pnl = float(session_cashflow.pop(symbol, 0.0))
                    if opened is not None:
                        start_index = int(opened.get("start_index", idx))
                        window = sim_events[start_index : idx + 1]
                        closed_by = "MANUAL"
                        for item in reversed(window):
                            if item.type != EventType.SIM_ORDER.value:
                                continue
                            item_payload = dict(getattr(item, "payload", {}) or {})
                            trigger = item_payload.get("trigger")
                            if isinstance(trigger, str) and trigger in {"TP", "SL"}:
                                closed_by = trigger
                                break

                        trades.append(
                            {
                                "session_index": int(len(trades)),
                                "symbol": symbol,
                                "ts_start_utc": str(opened.get("ts_start_utc", "") or ""),
                                "ts_end_utc": str(getattr(ev, "ts_utc", "") or ""),
                                "realized_pnl": float(pnl),
                                "closed_by": closed_by,
                                "total_events": int(len(window)),
                            }
                        )

            positions = sorted(
                active_positions.values(),
                key=lambda item: (
                    str(item.get("ts_position_utc") or ""),
                    str(item.get("symbol") or ""),
                ),
            )
            positions = positions[-pos_lim:]
            recent_trades = trades[-tr_lim:]

            gross_exposure = float(sum(float(item.get("gross_exposure") or 0.0) for item in positions))
            realized_pnl_closed_total = float(sum(float(item.get("realized_pnl") or 0.0) for item in trades))

            if positions or trades:
                status_value = "READY"
                primary_reason_code = "OK"
                recommended_operator_action = "SIM paper-trading telemetry is ready for operator review."
            elif sim_events:
                status_value = "PARTIAL"
                primary_reason_code = "SIM_PAPER_ACTIVITY_PARTIAL"
                recommended_operator_action = "SIM emitted partial paper-trading telemetry; inspect recent SIM events before trusting portfolio summaries."
            else:
                status_value = "EMPTY"
                primary_reason_code = "NO_SIM_PAPER_ACTIVITY"
                recommended_operator_action = "Run SIM until SIM_ORDER / SIM_EXECUTION / SIM_POSITION events appear."

            summary = (
                f"status={status_value} open_positions={len(positions)} closed_trades={len(trades)} "
                f"executions={executions_count} realized_closed_pnl={realized_pnl_closed_total} "
                f"gross_exposure={gross_exposure}"
            )

            sources_checked = ["events.jsonl", "SIM_ORDER", "SIM_EXECUTION", "SIM_POSITION"]

            out["sim_positions_surface"] = {
                "version": 1,
                "status": status_value,
                "open_positions_count": int(len(positions)),
                "gross_exposure": float(gross_exposure),
                "positions": positions,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": sources_checked,
            }

            out["sim_trades_surface"] = {
                "version": 1,
                "status": status_value,
                "trades_count": int(len(trades)),
                "recent_trades": recent_trades,
                "realized_pnl_closed_total": float(realized_pnl_closed_total),
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": sources_checked,
            }

            activity_state = "IDLE"
            if positions:
                activity_state = "OPEN_POSITIONS"
            elif trades or executions_count > 0:
                activity_state = "ACTIVE"

            if activity_state == "OPEN_POSITIONS":
                operator_headline = (
                    f"SIM trading active — {len(positions)} open position(s), "
                    f"realized closed pnl={realized_pnl_closed_total}."
                )
                operator_summary = (
                    f"Open simulated positions detected across {len(symbols_seen)} symbol(s); "
                    f"gross_exposure={gross_exposure}."
                )
            elif activity_state == "ACTIVE":
                operator_headline = (
                    f"SIM trading activity detected — closed_trades={len(trades)}, "
                    f"realized closed pnl={realized_pnl_closed_total}."
                )
                operator_summary = (
                    f"No open simulated positions right now; executions={executions_count}, "
                    f"closed_trades={len(trades)}."
                )
            else:
                operator_headline = "SIM paper-trading idle — no trading activity yet."
                operator_summary = (
                    "Run SIM until SIM_ORDER / SIM_EXECUTION / SIM_POSITION events appear."
                )

            out["sim_portfolio_surface"] = {
                "version": 1,
                "status": status_value,
                "activity_state": activity_state,
                "operator_headline": operator_headline,
                "operator_summary": operator_summary,
                "open_positions_count": int(len(positions)),
                "closed_trades_count": int(len(trades)),
                "executions_count": int(executions_count),
                "gross_exposure": float(gross_exposure),
                "realized_pnl_closed_total": float(realized_pnl_closed_total),
                "symbols_seen": sorted(symbols_seen),
                "warnings": warnings,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": sources_checked,
            }
            return out

        def _with_real_operator_cockpit_surfaces(
            status: dict,
            *,
            trade_limit: int = 8,
        ) -> dict:
            """
            1.0.4: REAL operator cockpit surfaces (derived; read-only).

            Contract:
              real_positions_surface: {
                version: int,
                status: EMPTY | PARTIAL | READY,
                open_positions_count: int,
                positions: list[dict],
                warnings: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }

              real_trades_surface: {
                version: int,
                status: EMPTY | PARTIAL | READY,
                trades_count: int,
                recent_trades: list[dict],
                warnings: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            tr_lim = int(trade_limit) if int(trade_limit) > 0 else 8
            evs = list(self._services.storage.iter_events(limit=max(200, tr_lim * 24)))

            requests_by_command_id: dict[str, dict] = {}
            accepted_trades: list[dict] = []
            warnings: list[str] = []

            def _to_float(v):
                try:
                    if v is None or v == "":
                        return None
                    return float(v)
                except Exception:
                    return None

            for ev in evs:
                typ = str(getattr(ev, "type", "") or "")
                payload = dict(getattr(ev, "payload", {}) or {})

                if typ == EventType.REAL_EXECUTION_REQUESTED.value:
                    command_id = payload.get("command_id")
                    if isinstance(command_id, str) and command_id:
                        requests_by_command_id[command_id] = {
                            "ts_utc": str(getattr(ev, "ts_utc", "") or ""),
                            "intent_id": payload.get("intent_id"),
                            "initiator": payload.get("initiator"),
                            "action": payload.get("action"),
                            "params": dict(payload.get("params") or {}),
                        }
                    continue

                if typ != EventType.REAL_EXECUTION_DECIDED.value:
                    continue

                command_id = payload.get("command_id")
                if not isinstance(command_id, str) or not command_id:
                    warnings.append("REAL_EXECUTION_DECIDED_MISSING_COMMAND_ID")
                    continue

                if payload.get("allowed") is not True:
                    continue

                req = requests_by_command_id.get(command_id) or {}
                req_params = dict(req.get("params") or {})
                details = dict(payload.get("details") or {})
                order_payload = dict(details.get("order_payload") or {})

                symbol = order_payload.get("symbol") or req_params.get("symbol")
                if isinstance(symbol, str) and symbol.strip():
                    symbol = symbol.strip().upper()
                else:
                    symbol = None

                action = req.get("action")
                if not isinstance(action, str) or not action.strip():
                    action = details.get("action")
                action = str(action).strip().upper() if isinstance(action, str) and action else "UNKNOWN"

                side = order_payload.get("side") or req_params.get("side")
                if not isinstance(side, str) or not side.strip():
                    if action == "OPEN":
                        side = "BUY"
                    elif action == "CLOSE":
                        side = "SELL"
                    else:
                        side = None
                side = str(side).strip().upper() if isinstance(side, str) and side else None

                quantity = order_payload.get("quantity")
                if quantity is None:
                    quantity = req_params.get("quantity", req_params.get("qty"))
                quantity_f = _to_float(quantity)

                quote_qty = order_payload.get("quoteOrderQty")
                if quote_qty is None:
                    quote_qty = req_params.get("quoteOrderQty", req_params.get("quote_qty"))
                quote_qty_f = _to_float(quote_qty)

                if symbol is None:
                    warnings.append("REAL_EXECUTION_ACCEPTED_MISSING_SYMBOL")
                if side is None:
                    warnings.append("REAL_EXECUTION_ACCEPTED_MISSING_SIDE")
                if quantity_f is None and quote_qty_f is None:
                    warnings.append("REAL_EXECUTION_ACCEPTED_MISSING_SIZE")

                accepted_trades.append(
                    {
                        "ts_utc": str(getattr(ev, "ts_utc", "") or req.get("ts_utc") or ""),
                        "intent_id": req.get("intent_id") if isinstance(req.get("intent_id"), str) else payload.get("intent_id"),
                        "command_id": command_id,
                        "symbol": symbol,
                        "action": action,
                        "side": side,
                        "quantity": quantity_f,
                        "quote_qty": quote_qty_f,
                        "initiator": req.get("initiator"),
                        "mode": details.get("mode"),
                        "status": payload.get("status"),
                        "reason_code": str(getattr(ev, "reason_code", "") or ""),
                    }
                )

            net_positions: dict[str, dict] = {}
            partial_positions = False
            for item in accepted_trades:
                symbol = item.get("symbol")
                side = item.get("side")
                qty = item.get("quantity")
                if not isinstance(symbol, str) or not symbol:
                    partial_positions = True
                    continue
                if side not in {"BUY", "SELL"}:
                    partial_positions = True
                    continue
                if not isinstance(qty, float) or qty <= 0:
                    partial_positions = True
                    continue

                pos = net_positions.setdefault(
                    symbol,
                    {
                        "symbol": symbol,
                        "net_qty": 0.0,
                        "buy_qty": 0.0,
                        "sell_qty": 0.0,
                        "last_trade_ts_utc": None,
                        "last_reason_code": None,
                    },
                )
                if side == "BUY":
                    pos["net_qty"] = float(pos.get("net_qty") or 0.0) + qty
                    pos["buy_qty"] = float(pos.get("buy_qty") or 0.0) + qty
                else:
                    pos["net_qty"] = float(pos.get("net_qty") or 0.0) - qty
                    pos["sell_qty"] = float(pos.get("sell_qty") or 0.0) + qty
                pos["last_trade_ts_utc"] = item.get("ts_utc")
                pos["last_reason_code"] = item.get("reason_code")

            positions = []
            for symbol, pos in net_positions.items():
                net_qty = float(pos.get("net_qty") or 0.0)
                if net_qty <= 0:
                    continue
                positions.append(
                    {
                        "symbol": symbol,
                        "net_qty": net_qty,
                        "buy_qty": float(pos.get("buy_qty") or 0.0),
                        "sell_qty": float(pos.get("sell_qty") or 0.0),
                        "last_trade_ts_utc": pos.get("last_trade_ts_utc"),
                        "last_reason_code": pos.get("last_reason_code"),
                    }
                )
            positions.sort(key=lambda x: str(x.get("symbol") or ""))

            recent_trades = accepted_trades[-tr_lim:]

            status_value = "EMPTY"
            primary_reason_code = "NO_REAL_EXECUTION_ACTIVITY"
            recommended_operator_action = "No accepted REAL execution attempts yet — review operator workflow and portfolio before enabling trading."
            if accepted_trades:
                status_value = "READY"
                primary_reason_code = "OK"
                recommended_operator_action = "REAL execution activity is available for operator review."
                if partial_positions:
                    status_value = "PARTIAL"
                    primary_reason_code = "REAL_EXECUTION_ACTIVITY_PARTIAL"
                    recommended_operator_action = "Some accepted REAL executions are missing symbol/size details — inspect execution request/decision artifacts before trusting positions."

            summary = (
                f"status={status_value} open_positions={len(positions)} trades={len(accepted_trades)} "
                f"warnings={len(warnings)}"
            )
            sources_checked = ["events.jsonl", "REAL_EXECUTION_REQUESTED", "REAL_EXECUTION_DECIDED"]
            dedup_warnings = sorted(set(str(x) for x in warnings))

            out["real_positions_surface"] = {
                "version": 1,
                "status": status_value,
                "open_positions_count": int(len(positions)),
                "positions": positions,
                "warnings": dedup_warnings,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": sources_checked,
            }
            out["real_trades_surface"] = {
                "version": 1,
                "status": status_value,
                "trades_count": int(len(accepted_trades)),
                "recent_trades": recent_trades,
                "warnings": dedup_warnings,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": sources_checked,
            }
            return out

        def _with_activity_feed_surface(status: dict, *, limit: int = 10) -> dict:
            """
            0.8.35: operator activity feed surface (derived; read-only).

            Contract:
              activity_feed_surface: {
                version: int,
                status: EMPTY | READY,
                items_count: int,
                items: list[dict],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            lim = int(limit) if int(limit) > 0 else 10
            evs = list(self._services.storage.iter_events(limit=max(50, lim * 4)))

            allowed_types = {
                EventType.SYSTEM_BOOT.value,
                EventType.SIM_OBSERVATION.value,
                EventType.SIM_ORDER.value,
                EventType.SIM_EXECUTION.value,
                EventType.SIM_POSITION.value,
            }

            def _event_activity_summary(ev: Event) -> str:
                payload = dict(getattr(ev, "payload", {}) or {})
                typ = str(getattr(ev, "type", "") or "")
                if typ == EventType.SYSTEM_BOOT.value:
                    return f"SYSTEM boot started ({str(getattr(ev, 'reason_code', '') or '')})."
                if typ == EventType.SIM_OBSERVATION.value:
                    symbol = payload.get("symbol")
                    price = payload.get("price")
                    ohlc = payload.get("ohlc") if isinstance(payload.get("ohlc"), dict) else {}
                    tf = ohlc.get("tf")
                    return f"Market observation {symbol or 'n/a'} price={price} tf={tf or 'n/a'}."
                if typ == EventType.SIM_ORDER.value:
                    return (
                        f"SIM order {payload.get('symbol') or 'n/a'} side={payload.get('side') or 'n/a'} "
                        f"trigger={payload.get('trigger') or 'n/a'}."
                    )
                if typ == EventType.SIM_EXECUTION.value:
                    return (
                        f"SIM execution {payload.get('symbol') or 'n/a'} side={payload.get('side') or 'n/a'} "
                        f"qty={payload.get('qty') or 'n/a'} price={payload.get('price') or 'n/a'}."
                    )
                if typ == EventType.SIM_POSITION.value:
                    return (
                        f"SIM position {payload.get('symbol') or 'n/a'} state={payload.get('state') or 'n/a'} "
                        f"qty={payload.get('qty') or 'n/a'}."
                    )
                return f"{typ} ({str(getattr(ev, 'reason_code', '') or '')})"

            items: list[dict] = []
            for ev in evs:
                typ = str(getattr(ev, "type", "") or "")
                if typ not in allowed_types:
                    continue
                items.append(
                    {
                        "ts_utc": str(getattr(ev, "ts_utc", "") or ""),
                        "event_type": typ,
                        "reason_code": str(getattr(ev, "reason_code", "") or ""),
                        "source": str(getattr(ev, "source", "") or ""),
                        "summary": _event_activity_summary(ev),
                    }
                )

            items = items[-lim:]

            if items:
                status_value = "READY"
                primary_reason_code = "OK"
                recommended_operator_action = "Recent activity feed is ready for operator review."
            else:
                status_value = "EMPTY"
                primary_reason_code = "NO_OPERATOR_ACTIVITY"
                recommended_operator_action = "Wait for SYSTEM_BOOT / SIM_* events before trusting Recent Activity."

            latest_event_type = items[-1].get("event_type") if items else None
            summary = (
                f"status={status_value} items={len(items)} latest_event={latest_event_type or 'n/a'}"
            )

            out["activity_feed_surface"] = {
                "version": 1,
                "status": status_value,
                "items_count": int(len(items)),
                "items": items,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": [
                    "events.jsonl",
                    "SYSTEM_BOOT",
                    "SIM_OBSERVATION",
                    "SIM_ORDER",
                    "SIM_EXECUTION",
                    "SIM_POSITION",
                ],
            }
            return out

        def _with_signals_explain_surface(status: dict) -> dict:
            """
            0.8.36: signals / narrative explain surface (derived; read-only).

            Combines already-derived operator surfaces:
              - market_chart_surface
              - sim_portfolio_surface
              - activity_feed_surface

            into a compact operator-facing why-summary.
            """
            out = dict(status)

            market = status.get("market_chart_surface") or {}
            if not isinstance(market, dict):
                market = {}

            portfolio = status.get("sim_portfolio_surface") or {}
            if not isinstance(portfolio, dict):
                portfolio = {}

            activity = status.get("activity_feed_surface") or {}
            if not isinstance(activity, dict):
                activity = {}

            market_status = str(market.get("status") or "EMPTY")
            market_trend = str(market.get("trend") or "UNKNOWN")
            latest_price = market.get("latest_price")
            sim_activity = str(portfolio.get("activity_state") or "IDLE")
            recent_activity_events = int(activity.get("items_count") or 0)

            narrative_parts: list[str] = []

            if market_status == "EMPTY":
                narrative_parts.append("Market diagnostics are still empty.")
            elif market_status == "PARTIAL":
                narrative_parts.append("Market diagnostics are partial.")
            elif market_trend == "UP":
                narrative_parts.append("Market trend appears upward according to latest observations.")
            elif market_trend == "DOWN":
                narrative_parts.append("Market trend appears downward according to latest observations.")
            else:
                narrative_parts.append("Market trend currently looks neutral or unclear.")

            if sim_activity == "OPEN_POSITIONS":
                narrative_parts.append("SIM trading currently has open positions active.")
            elif sim_activity == "ACTIVE":
                narrative_parts.append("Recent SIM trading activity detected without open positions.")
            else:
                narrative_parts.append("SIM trading is currently idle.")

            if recent_activity_events > 0:
                narrative_parts.append(
                    f"{recent_activity_events} recent operator-relevant event(s) are available in Recent Activity."
                )
            else:
                narrative_parts.append("No recent operator-relevant events are currently available.")

            narrative_summary = " ".join(narrative_parts)

            out["signals_explain_surface"] = {
                "version": 1,
                "status": "READY",
                "market_status": market_status,
                "market_trend": market_trend,
                "latest_price": latest_price,
                "sim_activity": sim_activity,
                "recent_activity_events": recent_activity_events,
                "narrative_summary": narrative_summary,
                "primary_reason_code": "OK",
                "recommended_operator_action": "Use Signals / Explain together with Market, SIM and Recent Activity panels for operator review.",
                "sources_checked": [
                    "market_chart_surface",
                    "sim_portfolio_surface",
                    "activity_feed_surface",
                ],
            }
            return out

        def _with_strategy_signaling_surface(status: dict) -> dict:
            """
            1.0.45: strategy signaling surface (derived; read-only).

            Combines:
              - strategy_intelligence
              - market_chart_surface
              - monitoring_state
              - real_strategy_operator_mode
              - real_strategy_instances

            into a deterministic, explainable signaling foundation.
            """
            out = dict(status)
            build_strategy_signaling_surface = __import__(
                "real.strategy_signaling",
                fromlist=["build_strategy_signaling_surface"],
            ).build_strategy_signaling_surface
            out["strategy_signaling"] = build_strategy_signaling_surface(out)
            return out

        def _with_real_final_acceptance_surface(status: dict) -> dict:
            """
            1.0.46: REAL final acceptance / latency surface (derived; read-only).

            Summarizes whether the bounded single-strategy REAL stack is
            acceptance-ready under current latency / risk / signaling /
            operator-mode constraints.

            No runtime mutation. No execution authority.
            """
            out = dict(status)
            out["real_final_acceptance"] = build_real_final_acceptance_surface(out)
            return out

        def _with_operator_attention_surface(status: dict) -> dict:
            """
            0.8.37: operator attention surface (derived; read-only).

            Highlights the most relevant operator-facing desktop zone
            (MARKET vs SIM vs SYSTEM) using already-derived snapshot/status surfaces.
            """
            out = dict(status)

            monitoring = out.get("monitoring_state") or {}
            if not isinstance(monitoring, dict):
                monitoring = {}

            ovs = out.get("operator_status_overview") or {}
            if not isinstance(ovs, dict):
                ovs = {}

            oes = out.get("operator_explain_summary") or {}
            if not isinstance(oes, dict):
                oes = {}

            market = out.get("market_chart_surface") or {}
            if not isinstance(market, dict):
                market = {}

            portfolio = out.get("sim_portfolio_surface") or {}
            if not isinstance(portfolio, dict):
                portfolio = {}

            activity = out.get("activity_feed_surface") or {}
            if not isinstance(activity, dict):
                activity = {}

            signals = out.get("signals_explain_surface") or {}
            if not isinstance(signals, dict):
                signals = {}

            rog = out.get("real_operator_gate") or {}
            if not isinstance(rog, dict):
                rog = {}

            ric = out.get("real_intent_chain") or {}
            if not isinstance(ric, dict):
                ric = {}

            monitoring_status = str(monitoring.get("status", "OK"))
            operator_priority = str(oes.get("operator_priority", "NORMAL"))
            focus_area = str(ovs.get("focus_area", "NORMAL"))
            market_status = str(market.get("status") or "EMPTY")
            snapshot_freshness = str(out.get("snapshot_freshness") or "UNKNOWN")
            sim_activity = str(portfolio.get("activity_state") or "IDLE")
            activity_items = int(activity.get("items_count") or 0)
            market_trend = str(signals.get("market_trend") or market.get("trend") or "UNKNOWN")

            real_gate_ready = bool(rog.get("ready", False))
            real_gate_summary = str(rog.get("summary") or "")
            real_intent_status = str(ric.get("status") or "EMPTY")
            real_intent_id = rog.get("intent_id")
            if not isinstance(real_intent_id, str) or not real_intent_id:
                ric_intent_id = ric.get("intent_id")
                real_intent_id = ric_intent_id if isinstance(ric_intent_id, str) and ric_intent_id else None

            real_confirm = rog.get("confirm") or {}
            if not isinstance(real_confirm, dict):
                real_confirm = {}
            real_confirm_status = str(real_confirm.get("status") or "EMPTY")

            real_blockers = rog.get("blockers") or []
            if not isinstance(real_blockers, list):
                real_blockers = []
            real_blocker_codes: list[str] = []
            for item in real_blockers:
                if not isinstance(item, dict):
                    continue
                code = item.get("code")
                if isinstance(code, str) and code:
                    real_blocker_codes.append(code)

            real_workflow_attention = (
                real_intent_status == "OK"
                and (
                    real_confirm_status == "NEED_CONFIRM"
                    or (not real_gate_ready)
                    or bool(real_blocker_codes)
                )
            )

            status_value = "OK"
            focus_zone = "MARKET"
            priority = "NORMAL"
            primary_reason_code = "OK"
            headline = "Primary operator focus: Market diagnostics."
            why_now = "Market and explain surfaces are the main review point while the system remains stable."
            recommended_operator_action = "Review Market and Signals / Explain panels for current operator context."
            attention_targets = ["MARKET_CHART", "SIGNALS_EXPLAIN"]

            if real_workflow_attention:
                status_value = "ATTENTION"
                focus_zone = "SYSTEM"
                priority = "HIGH" if real_confirm_status == "NEED_CONFIRM" or bool(real_blocker_codes) else "MEDIUM"
                primary_reason_code = str(real_blocker_codes[0] if real_blocker_codes else "REAL_OPERATOR_WORKFLOW")
                headline = f"Primary operator focus: REAL operator workflow ({primary_reason_code})."
                if real_confirm_status == "NEED_CONFIRM" and real_intent_id:
                    why_now = (
                        f"REAL intent {real_intent_id} is waiting for operator confirmation or gate resolution "
                        "before execution can be attempted."
                    )
                elif real_blocker_codes:
                    why_now = (
                        f"REAL operator gate is not ready ({', '.join(real_blocker_codes)}), "
                        "so execution context should be reviewed before trusting the intent path."
                    )
                else:
                    why_now = "REAL operator workflow currently requires operator review before execution can be attempted."

                if real_gate_summary and real_gate_summary != "READY":
                    recommended_operator_action = (
                        "Review Operator Hints and System Status Summary before attempting REAL execution: "
                        f"{real_gate_summary}"
                    )
                else:
                    recommended_operator_action = (
                        "Review Operator Hints, System Status Summary and Explain panels before attempting REAL execution."
                    )

                attention_targets = [
                    "OPERATOR_HINTS",
                    "SYSTEM_STATUS_SUMMARY",
                    "EXPLAIN",
                    "OPERATOR_STATUS_OVERVIEW",
                ]
            elif (
                monitoring_status in {"DEGRADED", "BLOCKED", "ATTENTION"}
                or operator_priority == "HIGH"
                or focus_area in {"SAFE_MODE", "COLD_START", "INCIDENT_REPLAY"}
                or bool(ovs.get("requires_operator_attention", False))
            ):
                status_value = "ATTENTION"
                focus_zone = "SYSTEM"
                priority = "HIGH" if operator_priority == "HIGH" or monitoring_status in {"DEGRADED", "BLOCKED"} else "MEDIUM"
                primary_reason_code = str(
                    monitoring.get("primary_reason_code")
                    or oes.get("primary_reason_code")
                    or ovs.get("primary_reason_code")
                    or "OPERATOR_ATTENTION"
                )
                headline = f"Primary operator focus: System diagnostics ({primary_reason_code})."
                why_now = str(
                    monitoring.get("headline")
                    or oes.get("headline")
                    or ovs.get("headline")
                    or "System diagnostics currently require operator attention."
                )
                recommended_operator_action = str(
                    monitoring.get("recommended_operator_action")
                    or oes.get("recommended_operator_action")
                    or ovs.get("recommended_operator_action")
                    or "Review system diagnostics before acting on market or SIM signals."
                )
                attention_targets = ["OPERATOR_STATUS_OVERVIEW", "MONITORING_STATE", "OPERATOR_EXPLAIN_SUMMARY"]
                if focus_area == "INCIDENT_REPLAY":
                    attention_targets.extend(["REPLAY_ANALYSIS", "INCIDENT_MODE", "INCIDENT_TIMELINE"])
                elif focus_area == "SAFE_MODE":
                    attention_targets.extend(["SAFE_MODE_EXPLAIN", "NOTIFICATIONS"])
                elif focus_area == "COLD_START":
                    attention_targets.extend(["COLD_START", "MONITORING_STATE"])
            elif market_status in {"EMPTY", "PARTIAL"} or snapshot_freshness == "STALE":
                status_value = "ATTENTION"
                focus_zone = "MARKET"
                priority = "MEDIUM"
                primary_reason_code = str(market.get("primary_reason_code") or "MARKET_ATTENTION")
                headline = f"Primary operator focus: Market diagnostics ({primary_reason_code})."
                if snapshot_freshness == "STALE":
                    why_now = "Snapshot freshness is stale, so market diagnostics need confirmation before operator trust."
                elif market_status == "EMPTY":
                    why_now = "Market diagnostics are still empty, so the chart should be watched until SIM_OBSERVATION arrives."
                else:
                    why_now = "Market diagnostics are partial, so price context should be reviewed carefully."
                recommended_operator_action = str(
                    market.get("recommended_operator_action")
                    or "Review Market Chart and Signals / Explain before relying on market context."
                )
                attention_targets = ["MARKET_CHART", "SIGNALS_EXPLAIN", "RECENT_ACTIVITY"]
            elif sim_activity in {"OPEN_POSITIONS", "ACTIVE"} or activity_items > 0:
                focus_zone = "SIM"
                priority = "MEDIUM" if sim_activity == "OPEN_POSITIONS" else "NORMAL"
                primary_reason_code = str(portfolio.get("primary_reason_code") or "SIM_ACTIVITY")
                headline = f"Primary operator focus: SIM activity ({sim_activity})."
                if sim_activity == "OPEN_POSITIONS":
                    why_now = "SIM currently has open positions, so portfolio state is the most relevant operator-facing zone."
                elif sim_activity == "ACTIVE":
                    why_now = "Recent SIM trading activity is present even without open positions."
                else:
                    why_now = f"Recent operator activity contains {activity_items} event(s) worth checking alongside SIM telemetry."
                recommended_operator_action = str(
                    portfolio.get("recommended_operator_action")
                    or "Review SIM Portfolio, Positions and Recent Activity panels."
                )
                attention_targets = ["SIM_PORTFOLIO", "SIM_POSITIONS", "SIM_TRADES", "RECENT_ACTIVITY"]
                if activity_items > 0:
                    attention_targets.append("SIGNALS_EXPLAIN")
            elif market_trend in {"UP", "DOWN"}:
                focus_zone = "MARKET"
                priority = "NORMAL"
                primary_reason_code = str(market.get("primary_reason_code") or "OK")
                headline = f"Primary operator focus: Market trend ({market_trend})."
                why_now = f"Market trend is {market_trend}, so Market and Signals / Explain remain the best operator-facing entry point."
                recommended_operator_action = "Review Market Chart together with Signals / Explain for current context."
                attention_targets = ["MARKET_CHART", "SIGNALS_EXPLAIN", "RECENT_ACTIVITY"]

            attention_targets = list(dict.fromkeys([x for x in attention_targets if isinstance(x, str) and x]))

            navigation_hints: list[dict] = []
            for target in attention_targets:
                navigation_hints.append(build_operator_navigation_hint(str(target)))

            primary_navigation_hint = (
                dict(navigation_hints[0])
                if navigation_hints
                else {
                    "target": "-",
                    "panel_key": "-",
                    "tab_key": "-",
                    "tab_name": "-",
                    "panel_title": "-",
                }
            )

            summary = (
                f"status={status_value} focus_zone={focus_zone} priority={priority} "
                f"reason={primary_reason_code} targets={','.join(attention_targets) or '-'}"
            )

            out["operator_attention_surface"] = {
                "version": 1,
                "status": status_value,
                "focus_zone": focus_zone,
                "priority": priority,
                "headline": headline,
                "why_now": why_now,
                "recommended_operator_action": recommended_operator_action,
                "attention_targets": attention_targets,
                "navigation_hints": navigation_hints,
                "primary_navigation_hint": primary_navigation_hint,
                "primary_reason_code": primary_reason_code,
                "sources_checked": [
                    "monitoring_state",
                    "operator_status_overview",
                    "operator_explain_summary",
                    "market_chart_surface",
                    "sim_portfolio_surface",
                    "activity_feed_surface",
                    "signals_explain_surface",
                    "real_operator_gate",
                    "real_intent_chain",
                ],
                "summary": summary,
            }
            return out

        def _with_monitoring_state(status: dict) -> dict:
            """
            0.8.25: monitoring state surface (derived; read-only).

            Contract:
              monitoring_state: {
                version: int,
                status: OK | ATTENTION | DEGRADED | BLOCKED,
                headline: str,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                snapshot_freshness: str | None,
                explain_readiness: str | None,
                explain_freshness: str | None,
                notifications_highest_severity: NONE | INFO | WARN | BLOCK,  # from notification_history
                focus_areas: list[str],
                requires_operator_attention: bool,
              }
            """
            out = dict(status)

            ovs = out.get("operator_status_overview") or {}
            if not isinstance(ovs, dict):
                ovs = {}

            er = out.get("explain_readiness") or {}
            if not isinstance(er, dict):
                er = {}

            iv = out.get("invariant_validation") or {}
            if not isinstance(iv, dict):
                iv = {}

            ef = out.get("explain_freshness") or {}
            if not isinstance(ef, dict):
                ef = {}

            cs = out.get("cold_start_diagnostics") or {}
            if not isinstance(cs, dict):
                cs = {}

            irr = out.get("incident_replay_readiness") or {}
            if not isinstance(irr, dict):
                irr = {}

            notification_history = out.get("notification_history") or []
            if not isinstance(notification_history, list):
                notification_history = []

            highest_rank = 0
            highest_severity = "NONE"
            highest_code = ""
            for item in notification_history:
                if not isinstance(item, dict):
                    continue
                code_raw = item.get("code")
                code_s = str(code_raw) if isinstance(code_raw, str) and code_raw else ""
                sev = str(item.get("severity", "INFO") or "INFO").upper()
                rank = 30 if sev == "BLOCK" else 20 if sev == "WARN" else 10 if sev == "INFO" else 0
                if rank > highest_rank:
                    highest_rank = rank
                    highest_severity = sev if sev in {"INFO", "WARN", "BLOCK"} else "INFO"
                    highest_code = code_s

            snapshot_freshness = out.get("snapshot_freshness")
            snapshot_freshness_s = str(snapshot_freshness) if isinstance(snapshot_freshness, str) and snapshot_freshness else None
            explain_readiness_status = str(er.get("status", "ATTENTION"))
            invariant_status = str(iv.get("status", "ATTENTION"))
            explain_freshness_status = str(ef.get("status", "ATTENTION"))
            overview_status = str(ovs.get("status", "ATTENTION"))
            cold_status = str(cs.get("status", "UNKNOWN"))
            irr_status = str(irr.get("status", "UNAVAILABLE"))

            focus_areas: list[str] = []
            if str(ovs.get("focus_area", "NORMAL")) != "NORMAL":
                focus_areas.append(str(ovs.get("focus_area", "NORMAL")))
            if snapshot_freshness_s == "STALE":
                focus_areas.append("SNAPSHOT")
            if explain_readiness_status != "READY" or explain_freshness_status != "FRESH":
                focus_areas.append("EXPLAIN")
            if invariant_status in {"ATTENTION", "BLOCKED"}:
                focus_areas.append("INVARIANTS")
            if highest_severity in {"WARN", "BLOCK"}:
                focus_areas.append("NOTIFICATIONS")
            if irr_status in {"EMPTY", "UNAVAILABLE", "PARTIAL"}:
                focus_areas.append("INCIDENT_REPLAY")
            if cold_status in {"DEGRADED", "BLOCKED"}:
                focus_areas.append("COLD_START")
            focus_areas = list(dict.fromkeys([x for x in focus_areas if isinstance(x, str) and x]))

            status_value = "OK"
            headline = "Monitoring surfaces are healthy for operator use."
            primary_reason_code = "OK"
            recommended_operator_action = "Continue monitoring."
            requires_attention = False

            if overview_status == "BLOCKED" or cold_status == "BLOCKED" or invariant_status == "BLOCKED":
                status_value = "BLOCKED"
                primary_reason_code = str(
                    iv.get("primary_reason_code")
                    or ovs.get("primary_reason_code")
                    or cs.get("primary_reason_code")
                    or "MONITORING_BLOCKED"
                )
                if invariant_status == "BLOCKED":
                    headline = "Monitoring state is blocked by invariant validation."
                    recommended_operator_action = str(
                        iv.get("recommended_operator_action")
                        or "Resolve invariant violations before relying on monitoring state."
                    )
                else:
                    headline = "Monitoring state is blocked by cold start or operator status."
                    recommended_operator_action = str(
                        ovs.get("recommended_operator_action")
                        or cs.get("blockers")
                        or "Resolve blocking diagnostics before relying on monitoring state."
                    )
                if not isinstance(recommended_operator_action, str) or not recommended_operator_action:
                    recommended_operator_action = "Resolve blocking diagnostics before relying on monitoring state."
                requires_attention = True
            elif overview_status == "DEGRADED" or highest_severity == "BLOCK" or explain_freshness_status == "STALE":
                status_value = "DEGRADED"
                if overview_status == "DEGRADED":
                    primary_reason_code = str(ovs.get("primary_reason_code", "MONITORING_DEGRADED"))
                    headline = "Monitoring state requires degraded-mode operator handling."
                    recommended_operator_action = str(
                        ovs.get(
                            "recommended_operator_action",
                            "Review degraded monitoring surfaces before operator action.",
                        )
                    )
                elif explain_freshness_status == "STALE":
                    primary_reason_code = str(ef.get("primary_reason_code", "EXPLAIN_SIGNAL_STALE"))
                    headline = "Monitoring state is degraded by stale explain freshness."
                    recommended_operator_action = str(
                        ef.get(
                            "recommended_operator_action",
                            "Refresh explain-driving inputs before trusting monitoring state.",
                        )
                    )
                elif highest_severity == "BLOCK" and highest_code:
                    primary_reason_code = highest_code
                    headline = "Monitoring state is degraded by blocking notifications."
                    recommended_operator_action = "Review blocking notifications before trusting monitoring surfaces."
                else:
                    primary_reason_code = "MONITORING_DEGRADED"
                    headline = "Monitoring state requires degraded-mode operator handling."
                    recommended_operator_action = "Review degraded monitoring surfaces before operator action."
                requires_attention = True
            elif (
                overview_status == "ATTENTION"
                or snapshot_freshness_s == "STALE"
                or explain_readiness_status != "READY"
                or invariant_status == "ATTENTION"
                or highest_severity == "WARN"
                or irr_status in {"EMPTY", "UNAVAILABLE", "PARTIAL"}
            ):
                status_value = "ATTENTION"
                if snapshot_freshness_s == "STALE":
                    primary_reason_code = "SNAPSHOT_STALE"
                    headline = "Monitoring state needs fresher snapshot data."
                    recommended_operator_action = "Refresh runtime snapshot before operator review."
                elif invariant_status == "ATTENTION":
                    primary_reason_code = str(iv.get("primary_reason_code", "INVARIANT_VALIDATION_ATTENTION"))
                    headline = "Monitoring state requires operator attention due to invariant validation."
                    recommended_operator_action = str(
                        iv.get(
                            "recommended_operator_action",
                            "Review invariant validation before relying on monitoring summaries.",
                        )
                    )
                elif explain_readiness_status != "READY":
                    primary_reason_code = str(er.get("primary_reason_code", "EXPLAIN_NOT_READY"))
                    headline = "Monitoring state is waiting for explain surfaces."
                    recommended_operator_action = str(
                        er.get(
                            "recommended_operator_action",
                            "Restore explain readiness before relying on monitoring summaries.",
                        )
                    )
                elif highest_severity == "WARN" and highest_code:
                    primary_reason_code = highest_code
                    headline = "Monitoring state includes warning-level notifications."
                    recommended_operator_action = "Review warning notifications during operator monitoring."
                elif irr_status in {"EMPTY", "UNAVAILABLE", "PARTIAL"}:
                    primary_reason_code = "INCIDENT_REPLAY_NOT_READY"
                    headline = "Monitoring state has incomplete incident / replay readiness."
                    recommended_operator_action = "Verify incident and replay artifacts if investigation readiness is required."
                else:
                    primary_reason_code = str(ovs.get("primary_reason_code", "MONITORING_ATTENTION"))
                    headline = "Monitoring state requires operator attention."
                    recommended_operator_action = str(
                        ovs.get(
                            "recommended_operator_action",
                            "Review monitoring surfaces before operator action.",
                        )
                    )
                requires_attention = True

            summary = (
                f"status={status_value} snapshot={snapshot_freshness_s or 'UNKNOWN'} explain_ready={explain_readiness_status} "
                f"invariants={invariant_status} explain_freshness={explain_freshness_status} notifications={highest_severity} replay={irr_status} "
                f"focus={','.join(focus_areas) or '-'}"
            )

            out["monitoring_state"] = {
                "version": 1,
                "status": status_value,
                "headline": headline,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "snapshot_freshness": snapshot_freshness_s,
                "explain_readiness": explain_readiness_status,
                "explain_freshness": explain_freshness_status,
                "notifications_highest_severity": highest_severity,
                "focus_areas": focus_areas,
                "requires_operator_attention": requires_attention,
            }
            return out

        def _with_recovery_wizard(status: dict) -> dict:
            """
            0.9.9: recovery wizard (derived; read-only).

            Contract:
              recovery_wizard: {
                version: int,
                status: READY | ATTENTION | BLOCKED,
                wizard_step: NONE | VERIFY | INVESTIGATE | COMPLETE,
                headline: str,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                next_steps: list[str],
                navigation_hints: list[str],
                sources_checked: list[str],
              }
            """
            out = dict(status)

            pr = out.get("position_recovery") or {}
            if not isinstance(pr, dict):
                pr = {}

            pr_status = str(pr.get("status") or "UNKNOWN")

            if pr_status in {"EMPTY", "RECOVERED"}:
                status_value = "READY"
                wizard_step = "COMPLETE"
                headline = "No recovery actions required"
                primary_reason_code = "RECOVERY_OK"
                recommended_operator_action = "System state is consistent after restart."
                next_steps: list[str] = []
                navigation_hints: list[str] = []
            elif pr_status == "PARTIAL":
                status_value = "ATTENTION"
                wizard_step = "VERIFY"
                headline = "Positions require verification"
                primary_reason_code = "RECOVERY_PARTIAL"
                recommended_operator_action = "Verify recovered positions before resuming operation."
                next_steps = [
                    "Review recovered positions",
                    "Validate exposure and PnL",
                ]
                navigation_hints = ["sim_positions_surface", "position_recovery"]
            elif pr_status == "INCONSISTENT":
                status_value = "BLOCKED"
                wizard_step = "INVESTIGATE"
                headline = "Recovery inconsistency detected"
                primary_reason_code = "RECOVERY_INCONSISTENT"
                recommended_operator_action = "Investigate recovery inconsistency before taking action."
                next_steps = [
                    "Check snapshot/state mismatch",
                    "Inspect replay analysis",
                ]
                navigation_hints = ["position_recovery", "replay_analysis", "cold_start_diagnostics"]
            else:
                status_value = "ATTENTION"
                wizard_step = "VERIFY"
                headline = "Recovery state unclear"
                primary_reason_code = "RECOVERY_UNKNOWN"
                recommended_operator_action = "Verify system state before proceeding."
                next_steps = [
                    "Check system inputs",
                    "Restart if needed",
                ]
                navigation_hints = ["position_recovery", "cold_start_diagnostics"]

            summary = (
                f"wizard={wizard_step} pr_status={pr_status} "
                f"headline={headline} next_steps={len(next_steps)}"
            )

            out["recovery_wizard"] = {
                "version": 1,
                "status": status_value,
                "wizard_step": wizard_step,
                "headline": headline,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "next_steps": next_steps,
                "navigation_hints": navigation_hints,
                "sources_checked": ["position_recovery"],
            }
            return out

        def _with_position_recovery(status: dict) -> dict:
            """
            0.9.8: position recovery after restart surface (derived; read-only).

            Contract:
              position_recovery: {
                version: int,
                status: EMPTY | RECOVERED | PARTIAL | INCONSISTENT | UNKNOWN,
                recovery_source: SNAPSHOT | STATE | REPLAY | NONE,
                positions_detected: int,
                positions_recovered: int,
                recovery_confidence: HIGH | MEDIUM | LOW,
                inconsistencies: list[str],
                warnings: list[str],
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            cold = out.get("cold_start_diagnostics") or {}
            if not isinstance(cold, dict):
                cold = {}

            sim_positions = out.get("sim_positions_surface") or {}
            if not isinstance(sim_positions, dict):
                sim_positions = {}

            replay = out.get("replay_analysis") or {}
            if not isinstance(replay, dict):
                replay = {}

            startup_path = str(cold.get("startup_path") or "UNKNOWN")
            sim_status = str(sim_positions.get("status") or "EMPTY")
            replay_status = str(replay.get("status") or "UNAVAILABLE")
            snapshot_artifact_status = str(out.get("snapshot_artifact_status") or "MISSING")
            state_artifact_status = str(out.get("state_artifact_status") or "MISSING")

            raw_positions = sim_positions.get("positions") or []
            if not isinstance(raw_positions, list):
                raw_positions = []

            try:
                positions_detected = int(sim_positions.get("open_positions_count") or len(raw_positions))
            except Exception:
                positions_detected = int(len(raw_positions))
            if positions_detected < 0:
                positions_detected = 0

            positions_recovered = 0
            inconsistencies: list[str] = []
            warnings: list[str] = []

            if startup_path == "SNAPSHOT":
                recovery_source = "SNAPSHOT"
            elif startup_path == "STATE_RESTORED":
                recovery_source = "STATE"
            elif startup_path == "EVENT_REPLAY":
                recovery_source = "REPLAY"
            else:
                recovery_source = "NONE"

            if snapshot_artifact_status == "INCOMPATIBLE":
                inconsistencies.append("SNAPSHOT_INCOMPATIBLE")
            if state_artifact_status == "INCOMPATIBLE":
                inconsistencies.append("STATE_INCOMPATIBLE")
            if sim_status == "PARTIAL":
                inconsistencies.append("SIM_POSITIONS_SURFACE_PARTIAL")

            if positions_detected <= 0 and sim_status == "EMPTY":
                status_value = "EMPTY"
                recovery_source = "NONE"
                recovery_confidence = "HIGH"
                primary_reason_code = "NO_OPEN_POSITIONS"
                recommended_operator_action = "No recovery action required."
            elif inconsistencies:
                status_value = "INCONSISTENT"
                recovery_confidence = "LOW"
                primary_reason_code = inconsistencies[0]
                recommended_operator_action = (
                    "Investigate recovery inputs before trusting restored positions after restart."
                )
            elif startup_path == "SNAPSHOT" and positions_detected > 0 and sim_status == "READY":
                status_value = "RECOVERED"
                positions_recovered = positions_detected
                recovery_confidence = "HIGH"
                primary_reason_code = "POSITION_RECOVERY_OK"
                recommended_operator_action = "Positions were recovered from snapshot-backed surfaces."
            elif startup_path == "STATE_RESTORED" and positions_detected > 0:
                status_value = "PARTIAL"
                positions_recovered = positions_detected
                recovery_confidence = "LOW"
                primary_reason_code = "POSITION_RECOVERY_PARTIAL_STATE"
                warnings.append("POSITIONS_RECOVERED_WITHOUT_SNAPSHOT")
                recommended_operator_action = (
                    "Verify restored positions manually because restart resumed from state without a trusted snapshot."
                )
            elif startup_path == "EVENT_REPLAY" and positions_detected > 0:
                status_value = "PARTIAL"
                positions_recovered = positions_detected
                recovery_confidence = "MEDIUM"
                primary_reason_code = "POSITION_RECOVERY_PARTIAL_REPLAY"
                warnings.append("POSITIONS_RECONSTRUCTED_FROM_REPLAY")
                recommended_operator_action = (
                    "Verify replay-reconstructed positions before trusting restart recovery."
                )
            else:
                status_value = "UNKNOWN"
                recovery_confidence = "LOW"
                primary_reason_code = "POSITION_RECOVERY_UNKNOWN"
                if positions_detected > 0:
                    warnings.append("POSITIONS_PRESENT_WITH_UNKNOWN_RECOVERY_PATH")
                recommended_operator_action = (
                    "Check snapshot/state/replay inputs before trusting recovered positions after restart."
                )

            summary = (
                f"status={status_value} source={recovery_source} detected={positions_detected} "
                f"recovered={positions_recovered} confidence={recovery_confidence} "
                f"replay_status={replay_status} inconsistencies={','.join(inconsistencies) or '-'} "
                f"warnings={','.join(warnings) or '-'}"
            )

            out["position_recovery"] = {
                "version": 1,
                "status": status_value,
                "recovery_source": recovery_source,
                "positions_detected": int(positions_detected),
                "positions_recovered": int(positions_recovered),
                "recovery_confidence": recovery_confidence,
                "inconsistencies": inconsistencies,
                "warnings": warnings,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": [
                    "cold_start_diagnostics",
                    "sim_positions_surface",
                    "replay_analysis",
                    "snapshot_artifact_status",
                    "state_artifact_status",
                ],
            }
            return out

        def _with_performance_contracts(status: dict) -> dict:
            """
            0.9.6: performance contracts diagnostics scaffold (derived; read-only).

            Contract:
              performance_contracts: {
                version: int,
                status: OK | ATTENTION | DEGRADED,
                contract_mode: RUNTIME_ENFORCEMENT,
                checkpoint: STABLE | SNAPSHOT_STALE | EXPLAIN_STALE | MONITORING_DEGRADED | MARKET_DATA_PARTIAL | ENFORCEMENT_UNOBSERVABLE,
                requires_attention: bool,
                cold_start_budget_sec: int,
                ram_budget_mb: int,
                ui_fps_budget: int,
                enforcement_status: ENFORCED | PARTIAL | UNOBSERVABLE,
                cold_start_contract_ok: bool,
                memory_contract_ok: bool,
                ui_fps_contract_ok: bool,
                enforcement_summary: str,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                sources_checked: list[str],
              }
            """
            out = dict(status)

            ef = out.get("explain_freshness") or {}
            if not isinstance(ef, dict):
                ef = {}

            monitoring = out.get("monitoring_state") or {}
            if not isinstance(monitoring, dict):
                monitoring = {}

            market = out.get("market_chart_surface") or {}
            if not isinstance(market, dict):
                market = {}

            snapshot_freshness = str(out.get("snapshot_freshness") or "UNKNOWN")
            snapshot_age_bucket = str(out.get("snapshot_age_bucket") or "UNKNOWN")
            explain_freshness_status = str(ef.get("status") or "ATTENTION")
            monitoring_status = str(monitoring.get("status") or "ATTENTION")
            market_status = str(market.get("status") or "EMPTY")

            contract_mode = "RUNTIME_ENFORCEMENT"
            cold_start_budget_sec = 3
            ram_budget_mb = 200
            ui_fps_budget = 30

            cold_start_contract_ok = snapshot_freshness == "FRESH" and snapshot_age_bucket not in {"STALE", "UNKNOWN"}
            memory_contract_ok = False
            ui_fps_contract_ok = False

            if cold_start_contract_ok and memory_contract_ok and ui_fps_contract_ok:
                enforcement_status = "ENFORCED"
            elif cold_start_contract_ok:
                enforcement_status = "PARTIAL"
            else:
                enforcement_status = "UNOBSERVABLE"

            enforcement_summary = (
                f"enforcement_status={enforcement_status} "
                f"cold_start={'OK' if cold_start_contract_ok else 'NO'} "
                f"memory={'OK' if memory_contract_ok else 'NO'} "
                f"ui_fps={'OK' if ui_fps_contract_ok else 'NO'}"
            )

            if snapshot_freshness == "STALE" or snapshot_age_bucket == "STALE":
                status_value = "DEGRADED"
                checkpoint = "SNAPSHOT_STALE"
                primary_reason_code = "SNAPSHOT_STALE"
                recommended_operator_action = "Refresh runtime snapshot before trusting performance-facing operator diagnostics."
            elif explain_freshness_status == "STALE":
                status_value = "DEGRADED"
                checkpoint = "EXPLAIN_STALE"
                primary_reason_code = str(ef.get("primary_reason_code") or "EXPLAIN_SIGNAL_STALE")
                recommended_operator_action = str(
                    ef.get("recommended_operator_action")
                    or "Refresh explain-driving inputs before trusting performance-facing operator diagnostics."
                )
            elif monitoring_status in {"DEGRADED", "BLOCKED"}:
                status_value = "DEGRADED"
                checkpoint = "MONITORING_DEGRADED"
                primary_reason_code = str(monitoring.get("primary_reason_code") or "MONITORING_DEGRADED")
                recommended_operator_action = str(
                    monitoring.get("recommended_operator_action")
                    or "Resolve degraded monitoring surfaces before trusting performance-facing operator diagnostics."
                )
            elif market_status in {"EMPTY", "PARTIAL"}:
                status_value = "ATTENTION"
                checkpoint = "MARKET_DATA_PARTIAL"
                primary_reason_code = str(market.get("primary_reason_code") or "MARKET_DATA_PARTIAL")
                recommended_operator_action = str(
                    market.get("recommended_operator_action")
                    or "Wait for fuller market chart data before treating UI-facing performance surfaces as healthy."
                )
            elif enforcement_status != "ENFORCED":
                status_value = "ATTENTION"
                checkpoint = "ENFORCEMENT_UNOBSERVABLE"
                primary_reason_code = "PERFORMANCE_ENFORCEMENT_UNOBSERVABLE"
                recommended_operator_action = (
                    "Cold start is observable, but RAM/FPS contracts are not yet observable through current read-only diagnostics."
                )
            else:
                status_value = "OK"
                checkpoint = "STABLE"
                primary_reason_code = "OK"
                recommended_operator_action = (
                    "Current runtime diagnostics satisfy the enforced performance-contract surface."
                )

            requires_attention = status_value != "OK"
            summary = (
                f"status={status_value} checkpoint={checkpoint} contract_mode={contract_mode} "
                f"snapshot={snapshot_freshness} explain_freshness={explain_freshness_status} "
                f"monitoring={monitoring_status} market={market_status} {enforcement_summary}"
            )

            out["performance_contracts"] = {
                "version": 1,
                "status": status_value,
                "contract_mode": contract_mode,
                "checkpoint": checkpoint,
                "requires_attention": requires_attention,
                "cold_start_budget_sec": cold_start_budget_sec,
                "ram_budget_mb": ram_budget_mb,
                "ui_fps_budget": ui_fps_budget,
                "enforcement_status": enforcement_status,
                "cold_start_contract_ok": cold_start_contract_ok,
                "memory_contract_ok": memory_contract_ok,
                "ui_fps_contract_ok": ui_fps_contract_ok,
                "enforcement_summary": enforcement_summary,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "sources_checked": [
                    "snapshot_freshness",
                    "explain_freshness",
                    "monitoring_state",
                    "market_chart_surface",
                ],
            }
            return out

        def _with_observability_layer(status: dict) -> dict:
            """
            0.8.46: centralized observability layer surface (derived; read-only).

            Contract:
              observability_layer: {
                version: int,
                status: OK | ATTENTION | DEGRADED | BLOCKED,
                headline: str,
                summary: str,
                primary_reason_code: str,
                recommended_operator_action: str,
                monitoring_status: str,
                cold_start_status: str,
                highest_notification_severity: NONE | INFO | WARN | BLOCK,
                notifications_count: int,
                activity_items_count: int,
                incident_timeline_items: int,
                recent_event_types: list[str],
                recent_notification_codes: list[str],
                focus_streams: list[str],
                sources: list[str],
              }
            """
            out = dict(status)

            monitoring = out.get("monitoring_state") or {}
            if not isinstance(monitoring, dict):
                monitoring = {}

            cold = out.get("cold_start_diagnostics") or {}
            if not isinstance(cold, dict):
                cold = {}

            activity = out.get("activity_feed_surface") or {}
            if not isinstance(activity, dict):
                activity = {}

            timeline = out.get("incident_timeline") or {}
            if not isinstance(timeline, dict):
                timeline = {}

            notification_history = out.get("notification_history") or []
            if not isinstance(notification_history, list):
                notification_history = []

            journal_tail = out.get("journal_tail") or []
            if not isinstance(journal_tail, list):
                journal_tail = []

            monitoring_status = str(monitoring.get("status", "ATTENTION"))
            cold_status = str(cold.get("status", "UNKNOWN"))
            highest_notification_severity = str(monitoring.get("notifications_highest_severity", "NONE"))
            notifications_count = len([x for x in notification_history if isinstance(x, dict)])
            activity_items_count = int(activity.get("items_count", 0)) if isinstance(activity.get("items_count"), int) else 0
            incident_timeline_items = int(timeline.get("item_count", 0)) if isinstance(timeline.get("item_count"), int) else 0

            recent_event_types: list[str] = []
            for item in journal_tail[-3:]:
                if not isinstance(item, dict):
                    continue
                event_type = str(item.get("event_type") or "").strip()
                if event_type:
                    recent_event_types.append(event_type)

            recent_notification_codes: list[str] = []
            for item in notification_history[-3:]:
                if not isinstance(item, dict):
                    continue
                code = str(item.get("code") or "").strip()
                if code:
                    recent_notification_codes.append(code)

            focus_streams: list[str] = []
            if notifications_count > 0:
                focus_streams.append("NOTIFICATIONS")
            if activity_items_count > 0:
                focus_streams.append("ACTIVITY")
            if incident_timeline_items > 0:
                focus_streams.append("INCIDENTS")
            if cold_status in {"DEGRADED", "BLOCKED"}:
                focus_streams.append("COLD_START")
            if monitoring_status in {"ATTENTION", "DEGRADED", "BLOCKED"}:
                focus_streams.append("MONITORING")
            focus_streams = list(dict.fromkeys([x for x in focus_streams if isinstance(x, str) and x]))

            status_value = "OK"
            headline = "Centralized observability layer is healthy for operator review."
            primary_reason_code = "OK"
            recommended_operator_action = "Continue monitoring centralized observability surfaces."

            if monitoring_status == "BLOCKED" or cold_status == "BLOCKED":
                status_value = "BLOCKED"
                primary_reason_code = str(
                    monitoring.get("primary_reason_code")
                    or cold.get("primary_reason_code")
                    or "OBSERVABILITY_BLOCKED"
                )
                headline = "Centralized observability layer is blocked by monitoring or cold start diagnostics."
                recommended_operator_action = str(
                    monitoring.get("recommended_operator_action")
                    or cold.get("summary")
                    or "Resolve blocking diagnostics before trusting observability surfaces."
                )
            elif monitoring_status == "DEGRADED" or highest_notification_severity == "BLOCK":
                status_value = "DEGRADED"
                primary_reason_code = str(
                    monitoring.get("primary_reason_code")
                    or (recent_notification_codes[-1] if recent_notification_codes else "OBSERVABILITY_DEGRADED")
                )
                headline = "Centralized observability layer is degraded."
                recommended_operator_action = str(
                    monitoring.get("recommended_operator_action")
                    or "Review blocking notifications and degraded monitoring surfaces."
                )
            elif (
                monitoring_status == "ATTENTION"
                or highest_notification_severity == "WARN"
                or cold_status == "DEGRADED"
            ):
                status_value = "ATTENTION"
                primary_reason_code = str(
                    monitoring.get("primary_reason_code")
                    or (recent_notification_codes[-1] if recent_notification_codes else "OBSERVABILITY_ATTENTION")
                )
                headline = "Centralized observability layer requires operator attention."
                recommended_operator_action = str(
                    monitoring.get("recommended_operator_action")
                    or cold.get("summary")
                    or "Review centralized observability surfaces before operator action."
                )

            summary = (
                f"status={status_value} monitoring={monitoring_status} cold_start={cold_status} "
                f"notifications={highest_notification_severity}/{notifications_count} "
                f"activity={activity_items_count} incidents={incident_timeline_items} "
                f"focus={','.join(focus_streams) or '-'}"
            )

            out["observability_layer"] = {
                "version": 1,
                "status": status_value,
                "headline": headline,
                "summary": summary,
                "primary_reason_code": primary_reason_code,
                "recommended_operator_action": recommended_operator_action,
                "monitoring_status": monitoring_status,
                "cold_start_status": cold_status,
                "highest_notification_severity": highest_notification_severity,
                "notifications_count": notifications_count,
                "activity_items_count": activity_items_count,
                "incident_timeline_items": incident_timeline_items,
                "recent_event_types": recent_event_types,
                "recent_notification_codes": recent_notification_codes,
                "focus_streams": focus_streams,
                "sources": [
                    "monitoring_state",
                    "cold_start_diagnostics",
                    "activity_feed_surface",
                    "incident_timeline",
                    "notification_history",
                    "journal_tail",
                ],
            }
            return out

        def _with_cold_start_diagnostics(status: dict, *, reason_code: str) -> dict:
            """
            0.8.11: cold start diagnostics surface (derived; read-only).

            Contract:
              cold_start_diagnostics: {
                version: int,
                status: READY | DEGRADED | BLOCKED | UNKNOWN,
                startup_path: SNAPSHOT | STATE_RESTORED | EVENT_REPLAY | SNAPSHOT_INCOMPATIBLE | UNKNOWN,
                summary: str,
                primary_reason_code: str,
                snapshot_present: bool,
                state_present: bool,
                replay_used: bool,
                snapshot_artifact_status: str | None,
                state_artifact_status: str | None,
                blockers: list[str],
              }
            """
            out = dict(status)

            snap_art_raw = out.get("snapshot_artifact_status")
            state_art_raw = out.get("state_artifact_status")

            snap_art = str(snap_art_raw) if isinstance(snap_art_raw, str) and snap_art_raw else None
            state_art = str(state_art_raw) if isinstance(state_art_raw, str) and state_art_raw else None

            surface = {
                "version": 1,
                "status": "UNKNOWN",
                "startup_path": "UNKNOWN",
                "summary": "cold start diagnostics unavailable",
                "primary_reason_code": str(reason_code) if reason_code else "UNKNOWN",
                "snapshot_present": False,
                "state_present": bool(state_art == "OK" or "state" in out),
                "replay_used": False,
                "snapshot_artifact_status": snap_art,
                "state_artifact_status": state_art,
                "blockers": [],
            }

            hard = {"INCOMPATIBLE", "CORRUPT", "BAD_META", "BAD_FORMAT", "BAD_SCHEMA_VERSION"}

            if reason_code == "OK":
                surface["startup_path"] = "SNAPSHOT"
                surface["snapshot_present"] = True
                if snap_art in hard:
                    surface["status"] = "BLOCKED"
                    surface["blockers"] = [f"SNAPSHOT_{snap_art}"]
                elif state_art in hard:
                    surface["status"] = "DEGRADED"
                    surface["blockers"] = [f"STATE_{state_art}"]
                else:
                    surface["status"] = "READY"

            elif reason_code == "STATE_RESTORED":
                surface["startup_path"] = "STATE_RESTORED"
                surface["snapshot_present"] = False
                surface["state_present"] = True
                surface["replay_used"] = False
                surface["status"] = "DEGRADED"
                surface["blockers"] = ["NO_SNAPSHOT"]

            elif reason_code == "REPLAYED":
                surface["startup_path"] = "EVENT_REPLAY"
                surface["snapshot_present"] = False
                surface["replay_used"] = True
                surface["status"] = "DEGRADED"
                surface["blockers"] = ["NO_SNAPSHOT"]

            elif reason_code == "SNAPSHOT_INCOMPATIBLE":
                surface["startup_path"] = "SNAPSHOT_INCOMPATIBLE"
                surface["snapshot_present"] = False
                surface["replay_used"] = False
                surface["status"] = "BLOCKED"
                surface["blockers"] = ["SNAPSHOT_INCOMPATIBLE"]

            elif reason_code == "STATE_INCOMPATIBLE":
                surface["startup_path"] = "STATE_INCOMPATIBLE"
                surface["snapshot_present"] = False
                surface["state_present"] = False
                surface["replay_used"] = False
                surface["status"] = "BLOCKED"
                surface["blockers"] = ["STATE_INCOMPATIBLE"]

            blockers_s = ",".join([str(x) for x in surface["blockers"] if isinstance(x, str) and x]) or "-"
            surface["summary"] = (
                f"path={surface['startup_path']} "
                f"snapshot={'yes' if surface['snapshot_present'] else 'no'} "
                f"state={surface['state_artifact_status'] or 'n/a'} "
                f"replay={'yes' if surface['replay_used'] else 'no'} "
                f"blockers={blockers_s}"
            )

            out["cold_start_diagnostics"] = dict(surface)
            return out

        def _state_compatibility_payload() -> dict:
            reject = getattr(self._services.storage, "last_state_reject_reason", None)
            observed = getattr(self._services.storage, "last_state_observed_schema_version", None)
            if not isinstance(reject, str) or not reject:
                return {}
            payload = {
                "state_reject_reason": reject,
                "state_observed_schema_version": int(observed) if observed is not None else None,
                "state_supported_schema_version": 1,
            }
            if reject == "FUTURE_SCHEMA":
                payload["hint"] = "Update the runtime to a version that supports this state schema, or migrate state.json."
            return payload

        def _status_str(v) -> str:
            # Accept both legacy Enum-like objects (with .value) and plain strings.
            if v is None:
                return StateArtifactStatus.MISSING
            if hasattr(v, "value"):
                vv = getattr(v, "value")
                if isinstance(vv, str):
                    return vv
            if isinstance(v, str):
                return v
            return str(v)

        def _build_enriched_snapshot(
            *,
            status: dict,
            snapshot_ts_utc: str,
            safe_mode_reason_code: str,
            ensure_time_fields: bool,
        ) -> CoreSnapshot:
            s0 = _with_safe_mode(dict(status), reason_code=safe_mode_reason_code)
            if ensure_time_fields:
                s0 = _with_time(s0)
            s1 = _with_freshness(s0, snapshot_ts_utc=snapshot_ts_utc)
            s2 = _with_notifications(s1)
            s3 = _with_notification_history(s2, limit=200)
            s4 = _with_incident_replay_readiness(s3)
            s5 = _with_safe_mode_explain(s4)
            s6 = _with_cold_start_diagnostics(s5, reason_code=safe_mode_reason_code)
            s7 = _with_operator_status_overview(s6)
            s8 = _with_replay_analysis(s7)
            s9 = _with_incident_mode(s8)
            s10 = _with_incident_timeline(s9)
            s11 = _with_explain_consistency(s10)
            s12 = _with_operator_explain_summary(s11)
            s13 = _with_behavior_change_control(s12)
            s14 = _with_invariant_validation(s13)
            s15 = _with_explain_readiness(s14)
            s16 = _with_explain_completeness(s15)
            s17 = _with_explain_source_matrix(s16)
            s18 = _with_explain_reason_registry_coverage(s17)
            s19 = _with_explain_freshness(s18, snapshot_ts_utc=snapshot_ts_utc)
            s20 = _with_market_chart_surface(s19)
            s21 = _with_sim_paper_trading_surfaces(s20)
            s22 = _with_real_operator_cockpit_surfaces(s21)
            s23 = _with_position_recovery(s22)
            s24 = _with_recovery_wizard(s23)
            s25 = _with_activity_feed_surface(s24)
            s26 = _with_signals_explain_surface(s25)
            s27 = _with_monitoring_state(s26)
            s28 = _with_strategy_signaling_surface(s27)
            s29 = _with_performance_contracts(s28)
            s30 = _with_real_final_acceptance_surface(s29)
            s31 = _with_observability_layer(s30)
            s32 = _with_operator_attention_surface(s31)
            return CoreSnapshot(ts_utc=snapshot_ts_utc, status=s32)

        snap = self._services.storage.read_snapshot()
        if snap is not None:
            # 0.1.x: snapshot -> UI sync: always expose state diagnostic + (if available) state content.
            state_status = self._services.storage.probe_state()

            # If snapshot already contains state (newer versions), keep it as-is,
            # but ensure time fields are always present for UI/diagnostics.
            if "state_artifact_status" in snap.status:
                status = dict(snap.status)
                status["state_artifact_status"] = _status_str(status.get("state_artifact_status"))

                if status.get("state_artifact_status") == "OK" and "state_schema_version" not in status:
                    st = self._services.storage.read_state()
                    if st is not None:
                        status["state_schema_version"] = int(st.schema_version)

                if "now_utc" in status and "clock_source" in status:
                    enriched = _build_enriched_snapshot(
                        status=status,
                        snapshot_ts_utc=snap.ts_utc,
                        safe_mode_reason_code="OK",
                        ensure_time_fields=False,
                    )
                    return StatusResult(snapshot=enriched, reason_code="OK")

                enriched = _build_enriched_snapshot(
                    status=status,
                    snapshot_ts_utc=snap.ts_utc,
                    safe_mode_reason_code="OK",
                    ensure_time_fields=True,
                )
                return StatusResult(snapshot=enriched, reason_code="OK")

            if state_status == StateArtifactStatus.OK:
                st = self._services.storage.read_state()
                if st is not None:
                    base = {
                        **dict(snap.status),
                        "state_artifact_status": "OK",
                        "state_schema_version": int(st.schema_version),
                        "state": dict(st.data),
                    }
                    enriched = _build_enriched_snapshot(
                        status=base,
                        snapshot_ts_utc=snap.ts_utc,
                        safe_mode_reason_code="OK",
                        ensure_time_fields=True,
                    )
                    return StatusResult(snapshot=enriched, reason_code="OK")
                state_status = StateArtifactStatus.CORRUPT

            base = {**dict(snap.status), "state_artifact_status": _status_str(state_status), **_state_compatibility_payload()}
            enriched = _build_enriched_snapshot(
                status=base,
                snapshot_ts_utc=snap.ts_utc,
                safe_mode_reason_code="OK",
                ensure_time_fields=True,
            )
            return StatusResult(snapshot=enriched, reason_code="OK")

        # 0.4.13: if snapshot exists but is rejected due to FUTURE_SCHEMA,
        # surface a deterministic, explain-friendly status instead of silent fallback.
        reject = getattr(self._services.storage, "last_snapshot_reject_reason", None)
        if reject == "FUTURE_SCHEMA":
            observed = getattr(self._services.storage, "last_snapshot_observed_schema_version", None)
            base = {
                "snapshot_artifact_status": "INCOMPATIBLE",
                "snapshot_reject_reason": "FUTURE_SCHEMA",
                "snapshot_observed_schema_version": int(observed) if observed is not None else None,
                "snapshot_supported_schema_version": 1,
                "hint": "Update the runtime to a version that supports this snapshot schema, or regenerate status.json.",
            }
            ts = self._services.clock.now_utc_iso()
            # Minimal snapshot to feed UI explain panel (snapshot.status is SSOT for UI rendering).
            enriched = _build_enriched_snapshot(
                status=base,
                snapshot_ts_utc=ts,
                safe_mode_reason_code="SNAPSHOT_INCOMPATIBLE",
                ensure_time_fields=True,
            )
            return StatusResult(snapshot=enriched, reason_code="SNAPSHOT_INCOMPATIBLE")

        # 0.1.x: cold start diagnostics via state.json.
        state_status = self._services.storage.probe_state()
        if state_status == StateArtifactStatus.OK:
            state = self._services.storage.read_state()
            if state is not None:
                base = {
                    "state_artifact_status": "OK",
                    "state_schema_version": int(state.schema_version),
                    "state": dict(state.data),
                }
                ts = self._services.clock.now_utc_iso()
                restored = _build_enriched_snapshot(
                    status=base,
                    snapshot_ts_utc=ts,
                    safe_mode_reason_code="STATE_RESTORED",
                    ensure_time_fields=True,
                )
                return StatusResult(snapshot=restored, reason_code="STATE_RESTORED")
            # If probe said OK but state can't be parsed, treat as corruption.
            state_status = StateArtifactStatus.CORRUPT

        # Minimal replay path: derive a tiny CoreSnapshot from recent events (read-only).
        events = list(self._services.storage.iter_events(limit=200))
        if not events:
            if state_status == StateArtifactStatus.MISSING:
                return StatusResult(snapshot=None, reason_code="NO_STATE")
            if state_status == StateArtifactStatus.CORRUPT:
                return StatusResult(snapshot=None, reason_code="CORRUPT_STATE")
            if state_status == StateArtifactStatus.INCOMPATIBLE:
                ts = self._services.clock.now_utc_iso()
                base = {
                    "state_artifact_status": "INCOMPATIBLE",
                    **_state_compatibility_payload(),
                }
                restored = _build_enriched_snapshot(
                    status=base,
                    snapshot_ts_utc=ts,
                    safe_mode_reason_code="STATE_INCOMPATIBLE",
                    ensure_time_fields=True,
                )
                return StatusResult(snapshot=restored, reason_code="STATE_INCOMPATIBLE")
            return StatusResult(snapshot=None, reason_code="NO_SNAPSHOT")

        last = events[-1]
        base = {
            "events_count": len(events),
            "state_artifact_status": _status_str(state_status),
            **_state_compatibility_payload(),
            "last_event": {
                "ts_utc": last.ts_utc,
                "type": last.type,
                "reason_code": last.reason_code,
                "source": last.source,
                "correlation_id": last.correlation_id,
                "why_not": last.why_not,
            },
            "reason_code": last.reason_code,
            "source": last.source,
            "correlation_id": last.correlation_id,
            "why_not": last.why_not,
        }
        ts = self._services.clock.now_utc_iso()
        replayed = _build_enriched_snapshot(
            status=base,
            snapshot_ts_utc=ts,
            safe_mode_reason_code="REPLAYED",
            ensure_time_fields=True,
        )
        return StatusResult(snapshot=replayed, reason_code="REPLAYED")

    def get_recent_events(self, limit: int = 200) -> EventsResult:
        if limit <= 0:
            return EventsResult(events=[], reason_code="BAD_LIMIT")
        events = list(self._services.storage.iter_events(limit=limit))
        if not events:
            return EventsResult(events=[], reason_code="NO_EVENTS")
        return EventsResult(events=events, reason_code="OK")
