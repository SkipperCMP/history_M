from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from contracts.events import Event
from sim.quality_metrics import compute_sim_self_quality_metrics
from scripts.headless_smoke import replay_run
from scripts.incident_mode import write_incident


_VOLATILE_PAYLOAD_KEYS = {
    "run_id",
    "replay_hash",
    "replay_spec_version",
    "decision_trace_ref",
    "trace_id",
    "ts_utc",
    # Common run-specific identifiers (may appear in payload)
    "order_id",
    "client_order_id",
    "position_id",
    "execution_id",
    "trade_id",
}


def _event_type_sequence_hash(events: list[Event]) -> str:
    s = "|".join([e.type for e in events])
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def _read_events_jsonl(path: Path) -> list[Event]:
    events: list[Event] = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        d = json.loads(ln)
        ev = Event.from_dict(d)
        if ev is None:
            raise ValueError(f"BAD_EVENT: {path.name}")
        events.append(ev)
    return events


def _normalize_any(obj: Any) -> Any:
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if not isinstance(k, str):
                continue
            # Drop volatile / run-specific keys.
            if k in _VOLATILE_PAYLOAD_KEYS:
                continue
            # Heuristic: drop any *_id keys (these are typically generated per run).
            if k.endswith("_id"):
                continue
            # Heuristic: drop timestamp keys (not stable between runs).
            if k.startswith("ts_") or k.endswith("_utc"):
                continue
            out[k] = _normalize_any(v)
        return out
    if isinstance(obj, list):
        return [_normalize_any(x) for x in obj]
    return obj


def _normalize_trace_payload(payload: Any) -> dict:
    if not isinstance(payload, dict):
        return {}
    return _normalize_any(payload)


def _decision_trace_norm_signature(trace_path: Path) -> dict:
    """
    Normalized decision trace signature.
    Goal: stable across different run_id for the same behavior.
    """
    total = 0
    h = hashlib.sha256()

    for ln in trace_path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        d = json.loads(ln)

        norm = {
            # keep behavior-relevant fields only (stable across different run_id)
            "event_type": d.get("event_type"),
            "reason_code": d.get("reason_code"),
            "source": d.get("source"),
            "payload": _normalize_trace_payload(d.get("payload")),
        }

        line = json.dumps(norm, ensure_ascii=False, sort_keys=True)
        h.update((line + "\n").encode("utf-8"))
        total += 1

    return {
        "decision_trace_norm_total": int(total),
        "decision_trace_norm_sha256": h.hexdigest(),
    }


@dataclass(frozen=True)
class CompareResult:
    ok: bool
    report: dict


def compare_runs(
    runtime_root: str,
    *,
    run_a: str,
    run_b: str,
    strict_trace: bool = False,
    write_report: bool = True,
    write_incident_artifact: bool = True,
) -> CompareResult:
    rr = Path(runtime_root)
    replays = rr / "replays"

    meta_a_path = replays / f"{run_a}.meta.json"
    meta_b_path = replays / f"{run_b}.meta.json"
    ev_a_path = replays / f"{run_a}.events.jsonl"
    ev_b_path = replays / f"{run_b}.events.jsonl"

    if not meta_a_path.exists() or not meta_b_path.exists() or not ev_a_path.exists() or not ev_b_path.exists():
        rep = {
            "status": "MISSING_ARTIFACT",
            "run_a": run_a,
            "run_b": run_b,
        }
        if write_incident_artifact:
            write_incident(
                runtime_root,
                kind="replay_compare",
                status="MISSING_ARTIFACT",
                run_ids=[run_a, run_b],
                artifacts={
                    "meta_a": meta_a_path.name,
                    "meta_b": meta_b_path.name,
                    "events_a": ev_a_path.name,
                    "events_b": ev_b_path.name,
                },
                details=rep,
            )
        return CompareResult(False, rep)

    # First validate each run artifact using replay runner (read-only).
    ra = replay_run(runtime_root, run_id=run_a)
    rb = replay_run(runtime_root, run_id=run_b)
    if ra != "OK" or rb != "OK":
        rep = {
            "status": "RUN_INVALID",
            "run_a": run_a,
            "run_b": run_b,
            "replay_run_a": ra,
            "replay_run_b": rb,
        }
        if write_incident_artifact:
            write_incident(
                runtime_root,
                kind="replay_compare",
                status="RUN_INVALID",
                run_ids=[run_a, run_b],
                artifacts={
                    "meta_a": meta_a_path.name,
                    "meta_b": meta_b_path.name,
                    "events_a": ev_a_path.name,
                    "events_b": ev_b_path.name,
                    "trace_a": (replays / f"{run_a}.decision_trace.jsonl").name,
                    "trace_b": (replays / f"{run_b}.decision_trace.jsonl").name,
                },
                details=rep,
            )
        return CompareResult(False, rep)

    meta_a = json.loads(meta_a_path.read_text(encoding="utf-8"))
    meta_b = json.loads(meta_b_path.read_text(encoding="utf-8"))

    events_a = _read_events_jsonl(ev_a_path)
    events_b = _read_events_jsonl(ev_b_path)

    sig_a = {
        "run_id": run_a,
        "replay_hash": meta_a.get("replay_hash"),
        "event_type_sequence_hash": _event_type_sequence_hash(events_a),
        "metrics": {
            "total_events": int(compute_sim_self_quality_metrics(events_a, run_id=run_a).total_events),
            "realized_pnl": float(compute_sim_self_quality_metrics(events_a, run_id=run_a).realized_pnl),
        },
    }
    sig_b = {
        "run_id": run_b,
        "replay_hash": meta_b.get("replay_hash"),
        "event_type_sequence_hash": _event_type_sequence_hash(events_b),
        "metrics": {
            "total_events": int(compute_sim_self_quality_metrics(events_b, run_id=run_b).total_events),
            "realized_pnl": float(compute_sim_self_quality_metrics(events_b, run_id=run_b).realized_pnl),
        },
    }

    # Decision trace signatures (optional).
    trace_a = replays / f"{run_a}.decision_trace.jsonl"
    trace_b = replays / f"{run_b}.decision_trace.jsonl"
    if trace_a.exists() and trace_b.exists():
        if strict_trace:
            sig_a["decision_trace"] = {
                "decision_trace_total": meta_a.get("decision_trace_total"),
                "decision_trace_sha256": meta_a.get("decision_trace_sha256"),
            }
            sig_b["decision_trace"] = {
                "decision_trace_total": meta_b.get("decision_trace_total"),
                "decision_trace_sha256": meta_b.get("decision_trace_sha256"),
            }
        else:
            sig_a["decision_trace"] = _decision_trace_norm_signature(trace_a)
            sig_b["decision_trace"] = _decision_trace_norm_signature(trace_b)

    diffs: list[str] = []

    # Compare replay_hash first: same replay_context is required.
    if sig_a.get("replay_hash") != sig_b.get("replay_hash"):
        diffs.append("replay_hash")

    if sig_a.get("event_type_sequence_hash") != sig_b.get("event_type_sequence_hash"):
        diffs.append("event_type_sequence_hash")

    if sig_a["metrics"]["total_events"] != sig_b["metrics"]["total_events"]:
        diffs.append("total_events")

    if abs(sig_a["metrics"]["realized_pnl"] - sig_b["metrics"]["realized_pnl"]) > 1e-9:
        diffs.append("realized_pnl")

    if "decision_trace" in sig_a and "decision_trace" in sig_b:
        if sig_a["decision_trace"] != sig_b["decision_trace"]:
            diffs.append("decision_trace")

    ok = len(diffs) == 0
    report = {
        "status": "MATCH" if ok else "MISMATCH",
        "strict_trace": bool(strict_trace),
        "compared_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "run_a": sig_a,
        "run_b": sig_b,
        "diffs": diffs,
    }

    if write_report:
        out = replays / f"compare_{run_a}__{run_b}.json"
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        report["report_artifact"] = out.name

    if (not ok) and write_incident_artifact:
        artifacts = {
            "meta_a": meta_a_path.name,
            "meta_b": meta_b_path.name,
            "events_a": ev_a_path.name,
            "events_b": ev_b_path.name,
            "trace_a": trace_a.name,
            "trace_b": trace_b.name,
        }
        if isinstance(report.get("report_artifact"), str) and report.get("report_artifact"):
            artifacts["compare_report"] = str(report.get("report_artifact"))
        write_incident(
            runtime_root,
            kind="replay_compare",
            status=str(report.get("status") or "MISMATCH"),
            run_ids=[run_a, run_b],
            artifacts=artifacts,
            details=report,
        )

    return CompareResult(ok, report)


def _main() -> int:
    ap = argparse.ArgumentParser(description="Compare two SIM replay run artifacts (behavior signature).")
    ap.add_argument("runtime_root", help="Runtime root dir (contains replays/)")
    ap.add_argument("--run-a", required=True, help="First run_id")
    ap.add_argument("--run-b", required=True, help="Second run_id")
    ap.add_argument("--strict-trace", action="store_true", help="Compare raw decision_trace_sha256 from meta (run-specific).")
    ap.add_argument("--no-report", action="store_true", help="Do not write compare_*.json artifact")
    args = ap.parse_args()

    res = compare_runs(
        args.runtime_root,
        run_a=str(args.run_a),
        run_b=str(args.run_b),
        strict_trace=bool(args.strict_trace),
        write_report=not bool(args.no_report),
    )

    print(json.dumps(res.report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if res.ok else 3


if __name__ == "__main__":
    raise SystemExit(_main())