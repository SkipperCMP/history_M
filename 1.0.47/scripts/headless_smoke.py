from __future__ import annotations

import argparse
import os
import hashlib
import time
import json
from pathlib import Path

from contracts.events import (
    BootMode,
    Event,
    EventType,
    SimTickKind,
    SystemBootReasonCode,
    SystemShutdownReasonCode,
    SystemCorrelationId,
)
from scripts.build_snapshot import build_snapshot
from sim.data_sources.market_hints import NullMarketHintsProvider
from sim.data_sources.scenario_market_hints import ScenarioMarketHintsProvider
from sim.passive_sim import PassiveSim
from sim.engine import run_strategy_sandbox, simulate_execution_from_proposals, build_scenario_proposals, SimExecutionState, bootstrap_tpsl
from sim.quality_metrics import compute_sim_self_quality_metrics, format_sim_self_quality_report
from sim.trade_sessions import build_trade_sessions, sessions_manifest_hash
from sim.data_sources.timer_source import TimerDataSource
from sim.scoutnotes_engine import ScoutNotesEngine
from sim.replay_hash import compute_replay_hash_v1
from scripts.incident_mode import write_incident
from core.clock.replay_clock import ReplayClock
from core.services import CoreServices

try:
    from bootstrap.app_context import build_app_context
    from bootstrap.wiring import build_core_services
except ModuleNotFoundError as e:
    # If this file is run directly ("python scripts/headless_smoke.py"),
    # project root is not on import path. We intentionally avoid sys.path hacks.
    # Canonical invocation is module mode:
    #   python -m scripts.headless_smoke
    if __name__ == "__main__":
        print("Run this as a module from project root:")
        print("  python -m scripts.headless_smoke")
        raise SystemExit(2)
    raise


def _runtime_root_hash(runtime_root: str) -> str:
    norm = os.path.normcase(os.path.abspath(runtime_root)).replace("\\", "/")
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def _tag_run_id(ev: Event, run_id: str) -> Event:
    # Event is frozen, but payload dict is mutable; extra keys are allowed by schema.
    p = ev.payload if isinstance(ev.payload, dict) else None
    if p is not None:
        p["run_id"] = run_id
    return ev


def _tag_replay_hash(ev: Event, replay_hash: str) -> Event:
    # Event is frozen, but payload dict is mutable; extra keys are allowed by schema.
    p = ev.payload if isinstance(ev.payload, dict) else None
    if p is not None:
        p["replay_hash"] = replay_hash
        p["replay_spec_version"] = 1
    return ev


def _tag_decision_trace_ref(ev: Event, decision_trace_ref: str) -> Event:
    # Event is frozen, but payload dict is mutable; extra keys are allowed by schema.
    p = ev.payload if isinstance(ev.payload, dict) else None
    if p is not None:
        p["decision_trace_ref"] = decision_trace_ref
    return ev


class GracefulShutdownProtocol:
    """Idempotent shutdown protocol for write-enabled headless smoke flows.

    Emits SYSTEM_SHUTDOWN events:
      - REQUESTED (once)
      - COMPLETED (once)

    This does not run in default read-only smoke mode.
    """

    def __init__(self, *, correlation_id: str, run_id: str = "", replay_hash: str = "") -> None:
        self._correlation_id = correlation_id
        self._run_id = run_id
        self._replay_hash = replay_hash
        self._requested = False
        self._completed = False

    def ensure_requested(self, *, now_utc: str, source: str = "SYSTEM") -> list[Event]:
        if self._requested:
            return []
        self._requested = True
        payload: dict = {"payload_version": 1}
        if self._run_id:
            payload["run_id"] = self._run_id
        if self._replay_hash:
            payload["replay_hash"] = self._replay_hash
            payload["replay_spec_version"] = 1
        return [
            Event(
                ts_utc=now_utc,
                type=EventType.SYSTEM_SHUTDOWN.value,
                reason_code=SystemShutdownReasonCode.SYSTEM_SHUTDOWN_REQUESTED.value,
                source=source,  # type: ignore[arg-type]
                correlation_id=self._correlation_id,
                why_not=None,
                payload=payload,
            )
        ]

    def ensure_completed(self, *, now_utc: str, source: str = "SYSTEM") -> list[Event]:
        out: list[Event] = []
        if not self._requested:
            out.extend(self.ensure_requested(now_utc=now_utc, source=source))
        if self._completed:
            return out
        self._completed = True
        payload: dict = {"payload_version": 1}
        if self._run_id:
            payload["run_id"] = self._run_id
        if self._replay_hash:
            payload["replay_hash"] = self._replay_hash
            payload["replay_spec_version"] = 1
        out.append(
            Event(
                ts_utc=now_utc,
                type=EventType.SYSTEM_SHUTDOWN.value,
                reason_code=SystemShutdownReasonCode.SYSTEM_SHUTDOWN_COMPLETED.value,
                source=source,  # type: ignore[arg-type]
                correlation_id=self._correlation_id,
                why_not=None,
                payload=payload,
            )
        )
        return out
        
        
def _event_type_sequence_hash(events: list[Event]) -> str:
    s = "|".join([e.type for e in events])
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


class _RunArtifactWriter:
    """Per-run event stream artifact writer (SIM-only).

    Writes runtime artifacts:
      runtime_root/replays/<run_id>.events.jsonl
      runtime_root/replays/<run_id>.meta.json

    Scope:
    - Used only by write-enabled SIM modes (e.g. headless_smoke --sim-autoloop).
    - Does not affect UI read-only guarantees.
    """

    def __init__(self, runtime_root: str, *, run_id: str) -> None:
        self._dir = Path(runtime_root) / "replays"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._events_path = self._dir / f"{run_id}.events.jsonl"
        self._meta_path = self._dir / f"{run_id}.meta.json"
        self._trace_path = self._dir / f"{run_id}.decision_trace.jsonl"
        self._sessions_path = self._dir / f"{run_id}.sessions.json"
        self._trace_hasher = hashlib.sha256()
        self._trace_total = 0

    def write_meta(self, meta: dict) -> None:
        # Atomic-ish write via tmp+replace.
        text = json.dumps(meta, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        tmp = self._meta_path.with_name(self._meta_path.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(self._meta_path)

    def append_event(self, ev: Event) -> None:
        line = json.dumps(ev.to_dict(), ensure_ascii=False)
        with self._events_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def append_decision_trace(self, trace: dict) -> None:
        # Append-only JSONL; hash is computed over UTF-8 bytes of each line + "\n".
        line = json.dumps(trace, ensure_ascii=False, sort_keys=True)
        b = (line + "\n").encode("utf-8")
        self._trace_hasher.update(b)
        self._trace_total += 1
        with self._trace_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def decision_trace_meta(self) -> dict:
        return {
            "decision_trace_artifact": self._trace_path.name,
            "decision_trace_total": int(self._trace_total),
            "decision_trace_sha256": self._trace_hasher.hexdigest(),
        }

    def write_sessions(self, sessions: list[dict]) -> None:
        # Atomic-ish write via tmp+replace.
        text = json.dumps({"sessions": list(sessions)}, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        tmp = self._sessions_path.with_name(self._sessions_path.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(self._sessions_path)

    def sessions_meta(self) -> dict:
        return {
            "sessions_artifact": self._sessions_path.name,
        }


def replay_run(runtime_root: str, *, run_id: str) -> str:
    """Replay runner (SIM-only, read-only).

    Source of truth: per-run event stream artifact.
    Validates meta assertions:
      - event_type_sequence_hash
      - realized_pnl
      - total_events
    """
    replays_dir = Path(runtime_root) / "replays"
    meta_path = replays_dir / f"{run_id}.meta.json"
    ev_path = replays_dir / f"{run_id}.events.jsonl"

    if not meta_path.exists() or not ev_path.exists():
        return "MISSING_ARTIFACT"

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    expected_hash = meta.get("event_type_sequence_hash")
    expected_pnl = meta.get("realized_pnl")
    expected_total = meta.get("total_events")
    expected_trace_total = meta.get("decision_trace_total")
    expected_trace_sha256 = meta.get("decision_trace_sha256")
    expected_sessions_hash = meta.get("sessions_manifest_sha256")
    expected_sessions_total = meta.get("sessions_total")
    sessions_artifact = meta.get("sessions_artifact")
    trace_path = replays_dir / f"{run_id}.decision_trace.jsonl"
    sessions_path = replays_dir / str(sessions_artifact or f"{run_id}.sessions.json")

    events: list[Event] = []
    for ln in ev_path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        d = json.loads(ln)
        ev = Event.from_dict(d)
        if ev is None:
            return "BAD_EVENT"
        events.append(ev)

    seq_hash = _event_type_sequence_hash(events)
    metrics = compute_sim_self_quality_metrics(events, run_id=run_id)

    try:
        exp_total_i = int(expected_total)
        exp_pnl_f = float(expected_pnl)
    except Exception:
        return "BAD_META"

    if seq_hash != expected_hash:
        return "MISMATCH"
    if int(metrics.total_events) != exp_total_i:
        return "MISMATCH"
    if abs(float(metrics.realized_pnl) - exp_pnl_f) > 1e-9:
        return "MISMATCH"

    # Optional decision trace validation (artifact v0.4.6+).
    if expected_trace_total is not None or expected_trace_sha256 is not None:
        if not trace_path.exists():
            return "MISSING_ARTIFACT"
        lines = trace_path.read_text(encoding="utf-8").splitlines()
        # Count only non-empty lines.
        lines_nz = [ln for ln in lines if ln.strip()]
        h = hashlib.sha256()
        for ln in lines_nz:
            h.update((ln + "\n").encode("utf-8"))
        try:
            exp_tr_total_i = int(expected_trace_total) if expected_trace_total is not None else None
        except Exception:
            return "BAD_META"
        if exp_tr_total_i is not None and len(lines_nz) != exp_tr_total_i:
            return "MISMATCH"
        if isinstance(expected_trace_sha256, str) and expected_trace_sha256:
            if h.hexdigest() != expected_trace_sha256:
                return "MISMATCH"

    # Optional sessions manifest validation (artifact v0.4.11+).
    if expected_sessions_hash is not None or expected_sessions_total is not None or sessions_artifact is not None:
        if not sessions_path.exists():
            return "MISSING_ARTIFACT"
        try:
            sdoc = json.loads(sessions_path.read_text(encoding="utf-8"))
        except Exception:
            return "BAD_META"
        items = sdoc.get("sessions")
        if not isinstance(items, list):
            return "BAD_META"

        # Rebuild from event stream and compare stable hash.
        try:
            rh = str(meta.get("replay_hash") or "")
        except Exception:
            rh = ""
        rebuilt = build_trade_sessions(events, run_id=run_id, replay_hash=rh)
        rebuilt_hash = sessions_manifest_hash(rebuilt)

        try:
            exp_s_total_i = int(expected_sessions_total) if expected_sessions_total is not None else None
        except Exception:
            return "BAD_META"
        if exp_s_total_i is not None and len(items) != exp_s_total_i:
            return "MISMATCH"
        # Also ensure rebuilt count matches stored list.
        if len(rebuilt) != len(items):
            return "MISMATCH"
        if isinstance(expected_sessions_hash, str) and expected_sessions_hash:
            if rebuilt_hash != expected_sessions_hash:
                return "MISMATCH"

    return "OK"


def smoke_status(
    runtime_root: str,
    append_one_event: bool = False,
    full_cycle: bool = False,
    sim_tick: bool = False,
    sim_tick_timer: bool = False,
    sim_tick_external: bool = False,
    sim_observation: bool = False,
    sim_strategy: str = "",
    sim_scenario: str = "",
    sim_fidelity: str = "low",
    sim_scenario_symbol: str = "BTCUSDT",
    sim_scenario_qty: float = 1.0,
    sim_scenario_order_type: str = "MARKET",
    sim_scenario_limit_price: float = 0.0,
    sim_autoloop: int = 0,
    sim_clock_mode: str = "wall",
    tpsl_bootstrap_tp_pct: float = 0.0,
    tpsl_bootstrap_sl_pct: float = 0.0,
    tpsl_bootstrap_trailing_step: float = 0.0,
    tpsl_bootstrap_trailing_offset: float = 0.0,
    tpsl_bootstrap_dynamic_sl_pct: float = 0.0,
    sim_pulse: int = 0,
    sim_pulse_sleep_ms: int = 0,
    replay_run_id: str = "",
) -> str:
    """
    Headless smoke check.

    Goal:
    - Validate wiring path: bootstrap -> core -> contracts(Storage) -> infra
    - No UI
    - Default is read-only.
    - If append_one_event=True, append exactly one event to prove replay path on real Storage.
    - If full_cycle=True, run opt-in full cycle: append -> build_snapshot -> OK (status.json).
    - If sim_tick=True, run passive SIM tick (reads StatusService, emits SIM_TICK event) (opt-in).
    """
    services = build_core_services(runtime_root=runtime_root)
    # 0.5.15: graceful shutdown protocol (write-enabled smoke only).
    # We only emit shutdown events when this smoke run is explicitly allowed to write events/artifacts.
    write_enabled = bool(
        append_one_event
        or full_cycle
        or sim_tick
        or sim_tick_timer
        or sim_tick_external
        or sim_observation
        or sim_autoloop
        or sim_pulse
    )

    shutdown = GracefulShutdownProtocol(
        correlation_id=SystemCorrelationId.CID_SYSTEM_SHUTDOWN.value,
        run_id="",
        replay_hash="",
    )

    if write_enabled:
        now0 = services.clock.now_utc_iso()
        for ev0 in shutdown.ensure_requested(now_utc=now0):
            services.storage.append_event(ev0)
    scout_engine = ScoutNotesEngine.default()
    exec_state = SimExecutionState()

    if full_cycle:
        # Full-cycle is intentionally write-enabled (opt-in).
        now = services.clock.now_utc_iso()
        services.storage.append_event(
            Event(
                ts_utc=now,
                type=EventType.SYSTEM_BOOT.value,
                reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                source="SYSTEM",
                correlation_id=SystemCorrelationId.CID_SMOKE_FULL_CYCLE.value,
                why_not=None,
                payload={
                    "payload_version": 1,
                    "boot_mode": BootMode.HEADLESS_SMOKE.value,
                    "runtime_root_hash": _runtime_root_hash(runtime_root),
                    "ts_boot_utc": now,
                },
            )
        )
        build_snapshot(runtime_root, events_limit=200)

    elif append_one_event:
        now = services.clock.now_utc_iso()
        services.storage.append_event(
            Event(
                ts_utc=now,
                type="SYSTEM_BOOT",
                reason_code=SystemBootReasonCode.SYSTEM_BOOT_START.value,
                source="SYSTEM",
                correlation_id=SystemCorrelationId.CID_SMOKE_APPEND_ONE.value,
                why_not=None,
                payload={
                    "payload_version": 1,
                    "boot_mode": BootMode.HEADLESS_SMOKE.value,
                    "runtime_root_hash": _runtime_root_hash(runtime_root),
                    "ts_boot_utc": now,
                },
            )
        )

    ctx = build_app_context(services)


    if replay_run_id and replay_run_id.strip():
        # Read-only replay validation (SIM-only).
        rid = replay_run_id.strip()
        st = replay_run(runtime_root, run_id=rid)
        if st != "OK":
            replays_dir = Path(runtime_root) / "replays"
            artifacts = {
                "meta": str((replays_dir / f"{rid}.meta.json").name),
                "events": str((replays_dir / f"{rid}.events.jsonl").name),
                "decision_trace": str((replays_dir / f"{rid}.decision_trace.jsonl").name),
            }
            write_incident(
                runtime_root,
                kind="replay_run",
                status=st,
                run_ids=[rid],
                artifacts=artifacts,
                details={
                    "hint": "python -m scripts.headless_smoke --runtime-root <RUNTIME_ROOT> --replay-run-id <RUN_ID>",
                },
            )
        return st
    if sim_autoloop and int(sim_autoloop) > 0:
        # SIM autoloop is write-enabled (opt-in):
        # TIMER tick -> append event -> observe -> executor -> build_snapshot -> repeat.
        # Stops early if TPSL closes the position.
        if sim_strategy == "rocket_2_anchors_sim":
            market_hints_dicts = [
                {"symbol": "ANCHOR1", "price": 100.0},
                {"symbol": "ANCHOR2", "price": 100.0},
                {"symbol": "ROCKET", "price": 103.0},
                {"symbol": "ROCKET", "price": 105.0},
                {"symbol": "ROCKET", "price": 108.0},
            ]
        else:
            market_hints_dicts = [
                {"symbol": "BTCUSDT", "price": 100.0},
                {"symbol": "BTCUSDT", "price": 101.0},
                {"symbol": "BTCUSDT", "price": 105.0},
                {"symbol": "BTCUSDT", "price": 99.0},
            ]

        market_hints = ScenarioMarketHintsProvider.from_dicts(market_hints_dicts, loop=True)

        wall_clock = services.clock

        n = int(sim_autoloop)
        boot_done = False
        realized_pnl = 0.0
        closed_by = ""
        obs_prices: dict[str, float] = {}

        run_start_utc = wall_clock.now_utc_iso()
        run_key = f"{run_start_utc}|autoloop|n={n}|strategy={sim_strategy}|scenario={sim_scenario}|fidelity={sim_fidelity}"
        run_id = "run_" + hashlib.sha1(run_key.encode("utf-8")).hexdigest()[:10]

        replay_context = {
            "replay_spec_version": 1,
            "mode": "sim_autoloop",
            "n": n,
            "strategy_id": sim_strategy or "",
            "scenario": sim_scenario or "",
            "scenario_symbol": sim_scenario_symbol,
            "scenario_qty": float(sim_scenario_qty),
            "scenario_order_type": str(sim_scenario_order_type),
            "scenario_limit_price": float(sim_scenario_limit_price),
            "fidelity": str(sim_fidelity),
            "tpsl_bootstrap": {
                "tp_pct": float(tpsl_bootstrap_tp_pct),
                "sl_pct": float(tpsl_bootstrap_sl_pct),
                "trailing_step": float(tpsl_bootstrap_trailing_step),
                "trailing_offset": float(tpsl_bootstrap_trailing_offset),
                "dynamic_sl_pct": float(tpsl_bootstrap_dynamic_sl_pct),
            },
            "market_hints": {
                "provider": "ScenarioMarketHintsProvider",
                "loop": True,
                "dicts": list(market_hints_dicts),
            },
        }
        replay_hash = compute_replay_hash_v1(replay_context=replay_context)

        mode = (sim_clock_mode or "wall").strip().lower()
        if mode == "replay":
            sim_clock = ReplayClock.from_replay_hash(replay_hash, step_ms=1000)
        else:
            sim_clock = wall_clock

        sim_services = CoreServices(clock=sim_clock, storage=services.storage)
        ps = PassiveSim(services=sim_services, status=ctx.status, market_hints=market_hints)
        ds = TimerDataSource(clock=sim_services.clock)

        art = _RunArtifactWriter(runtime_root, run_id=run_id)
        art.write_meta({
            "artifact_kind": "sim_run_event_stream",
            "artifact_version": 1,
            "run_id": run_id,
            "replay_hash": replay_hash,
            "replay_spec_version": 1,
            "ts_run_start_utc": run_start_utc,
            "replay_context": replay_context,
        })

        trace_index = 0

        for i in range(n):
            _ = ds.next_tick()
            ev = ps.tick(kind=SimTickKind.TIMER.value)
            tev = _tag_replay_hash(_tag_run_id(ev, run_id), replay_hash)
            services.storage.append_event(tev)
            art.append_event(tev)

            obs_ev = ps.observe()
            tobs = _tag_replay_hash(_tag_run_id(obs_ev, run_id), replay_hash)
            services.storage.append_event(tobs)
            art.append_event(tobs)

            now = sim_services.clock.now_utc_iso()
            obs_payload = obs_ev.payload if isinstance(obs_ev.payload, dict) else None

            # Autoloop proposals source:
            # - if sim_strategy is set -> Strategy Sandbox (observation-driven)
            # - else -> scenario proposals (one-shot entry)
            if sim_strategy:
                obs_for_strategy = obs_payload
                if isinstance(obs_payload, dict):
                    sym = obs_payload.get("symbol")
                    price = obs_payload.get("price")
                    if isinstance(sym, str) and sym.strip() and isinstance(price, (int, float)):
                        obs_prices[sym] = float(price)
                    obs_for_strategy = dict(obs_payload)
                    obs_for_strategy["market_prices"] = dict(obs_prices)

                proposal_events = run_strategy_sandbox(now_utc=now, strategy_id=sim_strategy, sim_observation=obs_for_strategy)
            else:
                scenario = sim_scenario or "buy"
                proposal_events = build_scenario_proposals(
                    now_utc=now,
                    scenario=scenario if i == 0 else "",
                    symbol=sim_scenario_symbol,
                    qty=sim_scenario_qty,
                    order_type=sim_scenario_order_type,
                    limit_price=(sim_scenario_limit_price if sim_scenario_limit_price > 0 else None),
                )

            for sev in proposal_events:
                trace_id = f"dt_{trace_index:06d}"
                trace_ref = f"trace://replay/{run_id}/{trace_id}"
                trace_index += 1

                tsev = _tag_replay_hash(_tag_run_id(sev, run_id), replay_hash)
                tsev = _tag_decision_trace_ref(tsev, trace_ref)

                services.storage.append_event(tsev)
                art.append_event(tsev)

                art.append_decision_trace({
                    "trace_id": trace_id,
                    "decision_trace_ref": trace_ref,
                    "run_id": run_id,
                    "replay_hash": replay_hash,
                    "ts_utc": tsev.ts_utc,
                    "event_type": tsev.type,
                    "reason_code": tsev.reason_code,
                    "source": tsev.source,
                    "correlation_id": tsev.correlation_id,
                    "payload": dict(tsev.payload) if isinstance(tsev.payload, dict) else {},
                })

            exec_events = simulate_execution_from_proposals(
                now_utc=now,
                sim_observation=obs_payload,
                proposal_events=list(proposal_events),
                state=exec_state,
                fidelity=str(sim_fidelity),
                replay_hash=replay_hash,
                tick_index=i,
            )

            for sev in exec_events:
                trace_id = f"dt_{trace_index:06d}"
                trace_ref = f"trace://replay/{run_id}/{trace_id}"
                trace_index += 1

                tsev = _tag_replay_hash(_tag_run_id(sev, run_id), replay_hash)
                tsev = _tag_decision_trace_ref(tsev, trace_ref)

                services.storage.append_event(tsev)
                art.append_event(tsev)

                art.append_decision_trace({
                    "trace_id": trace_id,
                    "decision_trace_ref": trace_ref,
                    "run_id": run_id,
                    "replay_hash": replay_hash,
                    "ts_utc": tsev.ts_utc,
                    "event_type": tsev.type,
                    "reason_code": tsev.reason_code,
                    "source": tsev.source,
                    "correlation_id": tsev.correlation_id,
                    "payload": dict(tsev.payload) if isinstance(tsev.payload, dict) else {},
                })
                if sev.type == EventType.SIM_EXECUTION.value and isinstance(sev.payload, dict):
                    side = sev.payload.get("side")
                    qty = float(sev.payload.get("qty") or 0.0)
                    price = float(sev.payload.get("price") or 0.0)
                    if side == "BUY":
                        realized_pnl -= qty * price
                    elif side == "SELL":
                        realized_pnl += qty * price

                if sev.type == EventType.SIM_ORDER.value and isinstance(sev.payload, dict):
                    trig = sev.payload.get("trigger")
                    if trig in {"TP", "SL"}:
                        closed_by = str(trig)

            # TPSL bootstrap: only after entry exists and only once.
            if not boot_done and exec_state.pos_qty > 1e-9:
                if any(
                    [
                        tpsl_bootstrap_tp_pct > 0,
                        tpsl_bootstrap_sl_pct > 0,
                        tpsl_bootstrap_trailing_step > 0,
                        tpsl_bootstrap_trailing_offset > 0,
                        0 < tpsl_bootstrap_dynamic_sl_pct < 1,
                    ]
                ):
                    bootstrap_tpsl(
                        exec_state,
                        entry_price=float(exec_state.pos_avg) if exec_state.pos_avg > 0 else 0.0,
                        tp_pct=(tpsl_bootstrap_tp_pct if tpsl_bootstrap_tp_pct > 0 else None),
                        sl_pct=(tpsl_bootstrap_sl_pct if tpsl_bootstrap_sl_pct > 0 else None),
                        trailing_step=(tpsl_bootstrap_trailing_step if tpsl_bootstrap_trailing_step > 0 else None),
                        trailing_offset=(tpsl_bootstrap_trailing_offset if tpsl_bootstrap_trailing_offset > 0 else None),
                        dynamic_sl_pct=(tpsl_bootstrap_dynamic_sl_pct if 0 < tpsl_bootstrap_dynamic_sl_pct < 1 else None),
                    )
                boot_done = True

            build_snapshot(runtime_root, events_limit=200)

            # Stop early if TPSL (or scenario close) closed the position.
            if boot_done and exec_state.pos_qty <= 1e-9:
                break

        # After autoloop, snapshot must exist.
        res = ctx.status.get_latest_snapshot()
        print(f"AUTOLOOP ticks={n} realized_pnl={realized_pnl:.6f} closed_by={closed_by or 'N/A'} replay_hash={replay_hash}")

        # SIM self-quality metrics (read-only): computed for current autoloop run only.
        tail = list(services.storage.iter_events(limit=5000))
        metrics = compute_sim_self_quality_metrics(tail, run_id=run_id)
        print(format_sim_self_quality_report(metrics, run_id=run_id))

        # Finalize per-run meta with assertions for replay runner.
        # Use only events of current run_id for sequence hash.
        evs_run = [e for e in tail if isinstance(e, Event) and isinstance(e.payload, dict) and e.payload.get("run_id") == run_id]
        art.write_meta({
            "artifact_kind": "sim_run_event_stream",
            "artifact_version": 1,
            "run_id": run_id,
            "replay_hash": replay_hash,
            "replay_spec_version": 1,
            "ts_run_start_utc": run_start_utc,
            "replay_context": replay_context,
            **art.decision_trace_meta(),
            "total_events": int(metrics.total_events),
            "realized_pnl": float(metrics.realized_pnl),
            "event_type_sequence_hash": _event_type_sequence_hash(evs_run),
        })

        # 0.4.11: trade sessions manifest (SIM-only).
        sessions = build_trade_sessions(evs_run, run_id=run_id, replay_hash=replay_hash)
        art.write_sessions([s.to_dict() for s in sessions])

        # Add sessions assertions to meta.
        meta2 = json.loads((Path(runtime_root) / "replays" / f"{run_id}.meta.json").read_text(encoding="utf-8"))
        meta2.update(
            {
                **art.sessions_meta(),
                "sessions_total": int(len(sessions)),
                "sessions_manifest_sha256": sessions_manifest_hash(sessions),
            }
        )
        art.write_meta(meta2)

        return res.reason_code
        
    if sim_pulse and int(sim_pulse) > 0:
        # SIM pulse is intentionally write-enabled (opt-in):
        # TIMER tick -> append event -> build_snapshot -> repeat.
        market_hints = NullMarketHintsProvider()
        if sim_strategy or sim_scenario or (sim_autoloop and int(sim_autoloop) > 0):
            # Deterministic fake market stream for SIM strategies/scenarios/execution (SIM-only, no IO).
            if sim_strategy == "rocket_2_anchors_sim":
                market_hints = ScenarioMarketHintsProvider.from_dicts(
                    [
                        {"symbol": "ANCHOR1", "price": 100.0},
                        {"symbol": "ANCHOR2", "price": 100.0},
                        {"symbol": "ROCKET", "price": 103.0},
                        {"symbol": "ROCKET", "price": 105.0},
                        {"symbol": "ROCKET", "price": 108.0},
                    ],
                    loop=True,
                )
            else:
                market_hints = ScenarioMarketHintsProvider.from_dicts(
                    [
                        {"symbol": "BTCUSDT", "price": 100.0},
                        {"symbol": "BTCUSDT", "price": 101.0},
                        {"symbol": "BTCUSDT", "price": 99.0},
                    ],
                    loop=True,
                )

        ps = PassiveSim(services=services, status=ctx.status, market_hints=market_hints)
        ds = TimerDataSource(clock=services.clock)

        n = int(sim_pulse)
        sleep_s = max(0, int(sim_pulse_sleep_ms)) / 1000.0
        scenario_done = False
        obs_prices: dict[str, float] = {}

        for _ in range(n):
            _ = ds.next_tick()  # contract exercised; timestamp comes from Clock
            ev = ps.tick(kind=SimTickKind.TIMER.value)
            services.storage.append_event(ev)

            if sim_strategy or sim_scenario:
                # Strategy/scenario may use SIM_OBSERVATION v2 (read-only telemetry).
                obs_ev = ps.observe()
                services.storage.append_event(obs_ev)

                now = services.clock.now_utc_iso()
                obs_payload = obs_ev.payload if isinstance(obs_ev.payload, dict) else None
                for sev in scout_engine.to_events(now_utc=now, sim_observation=obs_payload):
                    services.storage.append_event(sev)

                # Build local price cache for SIM demo strategies (triple-required).
                obs_for_strategy = obs_payload
                if isinstance(obs_payload, dict):
                    sym = obs_payload.get("symbol")
                    price = obs_payload.get("price")
                    if isinstance(sym, str) and sym.strip() and isinstance(price, (int, float)):
                        obs_prices[sym] = float(price)

                    obs_for_strategy = dict(obs_payload)
                    obs_for_strategy["market_prices"] = dict(obs_prices)

                if sim_strategy:
                    proposal_events = run_strategy_sandbox(now_utc=now, strategy_id=sim_strategy, sim_observation=obs_for_strategy)
                else:
                    if scenario_done:
                        proposal_events = []
                    else:
                        proposal_events = build_scenario_proposals(
                            now_utc=now,
                            scenario=sim_scenario,
                            symbol=sim_scenario_symbol,
                            qty=sim_scenario_qty,
                            order_type=sim_scenario_order_type,
                            limit_price=(sim_scenario_limit_price if sim_scenario_limit_price > 0 else None),
                        )
                        scenario_done = True

                for sev in proposal_events:
                    services.storage.append_event(sev)

                exec_events = simulate_execution_from_proposals(
                    now_utc=now,
                    sim_observation=obs_payload,
                    proposal_events=list(proposal_events),
                    state=exec_state,
                    fidelity=str(sim_fidelity),
                )
                for sev in exec_events:
                    services.storage.append_event(sev)

            build_snapshot(runtime_root, events_limit=200)
            if sleep_s > 0:
                time.sleep(sleep_s)

        # After pulse, snapshot must exist.
        res = ctx.status.get_latest_snapshot()
        return res.reason_code

    if sim_tick:
        # Passive SIM tick is intentionally write-enabled (opt-in).
        market_hints = NullMarketHintsProvider()
        if sim_strategy or sim_scenario:
            if sim_strategy == "rocket_2_anchors_sim":
                market_hints = ScenarioMarketHintsProvider.from_dicts(
                    [
                        {"symbol": "ANCHOR1", "price": 100.0},
                        {"symbol": "ANCHOR2", "price": 100.0},
                        {"symbol": "ROCKET", "price": 103.0},
                    ],
                    loop=True,
                )
            else:
                market_hints = ScenarioMarketHintsProvider.from_dicts(
                    [
                        {"symbol": "BTCUSDT", "price": 100.0},
                    ],
                    loop=True,
                )

        ps = PassiveSim(services=services, status=ctx.status, market_hints=market_hints)
        ev = ps.tick(kind=SimTickKind.HEARTBEAT.value)
        services.storage.append_event(ev)

        if sim_strategy or sim_scenario:
            obs_ev = ps.observe()
            services.storage.append_event(obs_ev)

            now = services.clock.now_utc_iso()
            obs_payload = obs_ev.payload if isinstance(obs_ev.payload, dict) else None
            for sev in scout_engine.to_events(now_utc=now, sim_observation=obs_payload):
                services.storage.append_event(sev)

            obs_for_strategy = obs_payload
            if isinstance(obs_payload, dict):
                sym = obs_payload.get("symbol")
                price = obs_payload.get("price")
                if isinstance(sym, str) and sym.strip() and isinstance(price, (int, float)):
                    obs_for_strategy = dict(obs_payload)
                    obs_for_strategy["market_prices"] = {str(sym): float(price)}

            if sim_strategy:
                proposal_events = run_strategy_sandbox(now_utc=now, strategy_id=sim_strategy, sim_observation=obs_for_strategy)
            else:
                proposal_events = build_scenario_proposals(
                    now_utc=now,
                    scenario=sim_scenario,
                    symbol=sim_scenario_symbol,
                    qty=sim_scenario_qty,
                    order_type=sim_scenario_order_type,
                    limit_price=(sim_scenario_limit_price if sim_scenario_limit_price > 0 else None),
                )

            for sev in proposal_events:
                services.storage.append_event(sev)

            exec_events = simulate_execution_from_proposals(
                now_utc=now,
                sim_observation=obs_payload,
                proposal_events=list(proposal_events),
                state=exec_state,
                fidelity=str(sim_fidelity),
            )
            for sev in exec_events:
                services.storage.append_event(sev)

        return "REPLAYED"

    if sim_tick_timer:
        ps = PassiveSim(services=services, status=ctx.status, market_hints=NullMarketHintsProvider())
        ev = ps.tick(kind=SimTickKind.TIMER.value)
        services.storage.append_event(ev)
        return "REPLAYED"

    if sim_tick_external:
        ps = PassiveSim(services=services, status=ctx.status, market_hints=NullMarketHintsProvider())
        ev = ps.tick(kind=SimTickKind.EXTERNAL.value)
        services.storage.append_event(ev)
        return "REPLAYED"

    if sim_observation:
        # Passive SIM observation is intentionally write-enabled (opt-in).
        ps = PassiveSim(services=services, status=ctx.status, market_hints=NullMarketHintsProvider())
        ev = ps.observe()
        services.storage.append_event(ev)
        return "REPLAYED"

    res = ctx.status.get_latest_snapshot()

    # 0.5.15: best-effort shutdown completion for write-enabled smoke runs.
    try:
        if "write_enabled" in locals() and write_enabled and (not full_cycle) and "services" in locals():
            now1 = services.clock.now_utc_iso()
            for ev1 in shutdown.ensure_completed(now_utc=now1):
                services.storage.append_event(ev1)
    except Exception:
        # Never break smoke result due to shutdown diagnostics.
        pass

    return res.reason_code


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="MontrixBot headless smoke check")
    p.add_argument(
        "--runtime-root",
        default="runtime",
        help="Path to runtime artifacts root (read-only for this smoke).",
    )
    p.add_argument(
        "--append-one-event",
        action="store_true",
        help="Append exactly one event before reading snapshot to prove replay path (opt-in).",
    )
    p.add_argument(
        "--full-cycle",
        action="store_true",
        help="Opt-in full cycle: append -> build_snapshot -> OK (writes status.json).",
    )
    p.add_argument(
        "--sim-tick",
        action="store_true",
        help="Opt-in passive SIM tick: read StatusService and emit SIM_TICK event (writes events.jsonl).",
    )
    p.add_argument(
        "--sim-tick-timer",
        action="store_true",
        help="Opt-in passive SIM tick (TIMER): emit SIM_TICK with tick_kind=TIMER (writes events.jsonl).",
    )
    p.add_argument(
        "--sim-tick-external",
        action="store_true",
        help="Opt-in passive SIM tick (EXTERNAL): emit SIM_TICK with tick_kind=EXTERNAL (writes events.jsonl).",
    )
    p.add_argument(
        "--sim-observation",
        action="store_true",
        help="Opt-in passive SIM observation: read StatusService and emit SIM_OBSERVATION event (writes events.jsonl).",
    )
    p.add_argument(
        "--sim-strategy",
        default="",
        help="Opt-in Strategy Sandbox on SIM tick: set strategy id (e.g. 'heartbeat'). Emits SIM_STRATEGY_PROPOSAL events (writes events.jsonl).",
    )
    p.add_argument(
        "--sim-scenario",
        default="",
        help="Opt-in SIM executable scenario (no strategy): one of 'buy', 'close', 'panic_sell'. Emits SIM_STRATEGY_PROPOSAL and execution telemetry.",
    )
    p.add_argument(
        "--sim-scenario-symbol",
        default="BTCUSDT",
        help="Scenario symbol (default BTCUSDT).",
    )
    p.add_argument(
        "--sim-scenario-qty",
        type=float,
        default=1.0,
        help="Scenario qty (default 1.0). For panic_sell, if qty<=0 then ALL position is used.",
    )
    p.add_argument(
        "--sim-scenario-order-type",
        default="MARKET",
        help="Scenario order type: MARKET or LIMIT (panic_sell forces MARKET).",
    )
    p.add_argument(
        "--sim-scenario-limit-price",
        type=float,
        default=0.0,
        help="Scenario limit price (only for LIMIT).",
    )
    p.add_argument(
        "--sim-autoloop",
        type=int,
        default=0,
        help="Opt-in SIM autoloop: N TIMER ticks with observation+executor; stops early if position closes by TP/SL (writes status.json).",
    )
    p.add_argument(
        "--sim-clock-mode",
        default="wall",
        choices=["wall", "replay"],
        help="SIM clock mode: wall (default) or replay (deterministic time derived from replay_hash).",
    )
    p.add_argument(
        "--sim-fidelity",
        default="low",
        choices=["low", "medium", "high"],
        help="SIM execution fidelity model: low (mid fill), medium (spread), high (spread+deterministic slippage).",
    )
    p.add_argument(
        "--tpsl-bootstrap-tp-pct",
        type=float,
        default=0.0,
        help="TPSL bootstrap: TP percent from entry (e.g. 0.05 = +5%%). Applied only if TP not set.",
    )
    p.add_argument(
        "--tpsl-bootstrap-sl-pct",
        type=float,
        default=0.0,
        help="TPSL bootstrap: SL percent from entry (e.g. 0.05 = -5%%). Applied only if SL not set.",
    )
    p.add_argument(
        "--tpsl-bootstrap-trailing-step",
        type=float,
        default=0.0,
        help="TPSL bootstrap: trailing_step (price units). Applied only if trailing_step not set.",
    )
    p.add_argument(
        "--tpsl-bootstrap-trailing-offset",
        type=float,
        default=0.0,
        help="TPSL bootstrap: trailing_offset (price units). Applied only if trailing_offset not set.",
    )
    p.add_argument(
        "--tpsl-bootstrap-dynamic-sl-pct",
        type=float,
        default=0.0,
        help="TPSL bootstrap: dynamic_sl_pct (0..1). Applied only if dynamic_sl_pct not set.",
    )
    p.add_argument(
        "--sim-pulse",
        type=int,
        default=0,
        help="Opt-in SIM pulse: N timer ticks -> append SIM_TICK -> build_snapshot (writes status.json).",
    )
    p.add_argument(
        "--sim-pulse-sleep-ms",
        type=int,
        default=0,
        help="Optional sleep between pulse iterations (milliseconds).",
    )
    p.add_argument(
        "--replay-run-id",
        default="",
        help="Read-only replay validation: run_id from runtime_root/replays/<run_id>.* artifacts.",
    )
    args = p.parse_args(argv)

    append_env = os.environ.get("MB_SMOKE_APPEND_EVENT", "").strip()
    full_env = os.environ.get("MB_SMOKE_FULL_CYCLE", "").strip()
    sim_env = os.environ.get("MB_SMOKE_SIM_TICK", "").strip()
    sim_timer_env = os.environ.get("MB_SMOKE_SIM_TICK_TIMER", "").strip()
    sim_external_env = os.environ.get("MB_SMOKE_SIM_TICK_EXTERNAL", "").strip()
    sim_obs_env = os.environ.get("MB_SMOKE_SIM_OBSERVATION", "").strip()
    sim_strategy_env = os.environ.get("MB_SMOKE_SIM_STRATEGY", "").strip()
    sim_pulse_env = os.environ.get("MB_SMOKE_SIM_PULSE", "").strip()
    sim_pulse_sleep_env = os.environ.get("MB_SMOKE_SIM_PULSE_SLEEP_MS", "").strip()
    sim_scenario_env = os.environ.get("MB_SMOKE_SIM_SCENARIO", "").strip()

    append_one_event = args.append_one_event or (append_env == "1")
    full_cycle = args.full_cycle or (full_env == "1")
    sim_tick = args.sim_tick or (sim_env == "1")
    sim_tick_timer = args.sim_tick_timer or (sim_timer_env == "1")
    sim_tick_external = args.sim_tick_external or (sim_external_env == "1")
    sim_observation = args.sim_observation or (sim_obs_env == "1")
    sim_strategy = args.sim_strategy.strip() or sim_strategy_env.strip()
    sim_scenario = args.sim_scenario.strip() or sim_scenario_env.strip()
    sim_pulse = int(args.sim_pulse) if int(args.sim_pulse) > 0 else (int(sim_pulse_env) if sim_pulse_env.isdigit() else 0)
    sim_pulse_sleep_ms = int(args.sim_pulse_sleep_ms) if int(args.sim_pulse_sleep_ms) > 0 else (int(sim_pulse_sleep_env) if sim_pulse_sleep_env.isdigit() else 0)

    reason = smoke_status(
        args.runtime_root,
        append_one_event=append_one_event,
        full_cycle=full_cycle,
        sim_tick=sim_tick,
        sim_tick_timer=sim_tick_timer,
        sim_tick_external=sim_tick_external,
        sim_observation=sim_observation,
        sim_strategy=sim_strategy,
        sim_scenario=sim_scenario,
        sim_fidelity=str(args.sim_fidelity),
        sim_scenario_symbol=args.sim_scenario_symbol,
        sim_scenario_qty=float(args.sim_scenario_qty),
        sim_scenario_order_type=args.sim_scenario_order_type,
        sim_scenario_limit_price=float(args.sim_scenario_limit_price),
        sim_autoloop=int(args.sim_autoloop),
        sim_clock_mode=str(args.sim_clock_mode),
        tpsl_bootstrap_tp_pct=float(args.tpsl_bootstrap_tp_pct),
        tpsl_bootstrap_sl_pct=float(args.tpsl_bootstrap_sl_pct),
        tpsl_bootstrap_trailing_step=float(args.tpsl_bootstrap_trailing_step),
        tpsl_bootstrap_trailing_offset=float(args.tpsl_bootstrap_trailing_offset),
        tpsl_bootstrap_dynamic_sl_pct=float(args.tpsl_bootstrap_dynamic_sl_pct),
        sim_pulse=sim_pulse,
        sim_pulse_sleep_ms=sim_pulse_sleep_ms,
        replay_run_id=str(args.replay_run_id),
    )
    print(reason)
    # NO_SNAPSHOT is a valid outcome for a clean runtime with no events and no snapshot.
    # REPLAYED is a valid outcome when events exist but snapshot artifact is absent.
    # OK is a valid outcome when status.json snapshot artifact exists (e.g. full-cycle).
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
