from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

from contracts.events import Event


@dataclass(frozen=True)
class SimSelfQualityMetrics:
    # Core counts
    total_events: int
    by_type: Dict[str, int]

    # Coverage / signals
    symbols_seen: List[str]
    tp_triggers: int
    sl_triggers: int

    # Execution sanity / pnl
    executions: int
    realized_pnl: float

    # Diagnostics
    warnings: List[str]

    def to_dict(self) -> dict:
        return {
            "total_events": int(self.total_events),
            "by_type": dict(self.by_type),
            "symbols_seen": list(self.symbols_seen),
            "tp_triggers": int(self.tp_triggers),
            "sl_triggers": int(self.sl_triggers),
            "executions": int(self.executions),
            "realized_pnl": float(self.realized_pnl),
            "warnings": list(self.warnings),
        }


def _ev_symbol(ev: Event) -> Optional[str]:
    p = ev.payload if isinstance(ev.payload, dict) else None
    if not p:
        return None
    s = p.get("symbol")
    if isinstance(s, str) and s.strip():
        return s.strip()
    return None


def _ev_run_id(ev: Event) -> Optional[str]:
    p = ev.payload if isinstance(ev.payload, dict) else None
    if not p:
        return None
    rid = p.get("run_id")
    if isinstance(rid, str) and rid.strip():
        return rid.strip()
    return None


def compute_sim_self_quality_metrics(events: Iterable[Event], *, run_id: str | None = None) -> SimSelfQualityMetrics:
    by_type: Dict[str, int] = {}
    symbols: Set[str] = set()

    tp_triggers = 0
    sl_triggers = 0

    executions = 0
    realized_pnl = 0.0

    warnings: List[str] = []

    total = 0
    for ev in events:
        if run_id is not None:
            rid = _ev_run_id(ev)
            if rid != run_id:
                continue

        total += 1
        by_type[ev.type] = int(by_type.get(ev.type, 0)) + 1

        sym = _ev_symbol(ev)
        if sym:
            symbols.add(sym)

        # Trigger stats from SIM_ORDER
        if ev.type == "SIM_ORDER":
            p = ev.payload if isinstance(ev.payload, dict) else None
            trig = (p or {}).get("trigger")
            if trig == "TP":
                tp_triggers += 1
            elif trig == "SL":
                sl_triggers += 1

        # Simple realized PnL from SIM_EXECUTION (BUY negative cashflow, SELL positive)
        if ev.type == "SIM_EXECUTION":
            executions += 1
            p = ev.payload if isinstance(ev.payload, dict) else None
            if not p:
                warnings.append("SIM_EXECUTION missing payload")
                continue

            side = p.get("side")
            qty = p.get("qty")
            price = p.get("price")

            if side not in {"BUY", "SELL"}:
                warnings.append("SIM_EXECUTION bad side")
                continue

            try:
                q = float(qty)
                pr = float(price)
            except Exception:
                warnings.append("SIM_EXECUTION bad qty/price")
                continue

            if q <= 0 or pr <= 0:
                warnings.append("SIM_EXECUTION non-positive qty/price")
                continue

            if side == "BUY":
                realized_pnl -= q * pr
            else:
                realized_pnl += q * pr

    # Lightweight sanity expectations (SIM sandbox oriented)
    if total == 0:
        warnings.append("NO_EVENTS")
    if by_type.get("SIM_TICK", 0) > 0 and by_type.get("SIM_OBSERVATION", 0) == 0:
        warnings.append("TICKS_WITHOUT_OBSERVATION")
    if by_type.get("SIM_ORDER", 0) > 0 and by_type.get("SIM_EXECUTION", 0) == 0:
        warnings.append("ORDERS_WITHOUT_EXECUTIONS")

    return SimSelfQualityMetrics(
        total_events=int(total),
        by_type=by_type,
        symbols_seen=sorted(symbols),
        tp_triggers=int(tp_triggers),
        sl_triggers=int(sl_triggers),
        executions=int(executions),
        realized_pnl=float(realized_pnl),
        warnings=warnings,
    )


def format_sim_self_quality_report(m: SimSelfQualityMetrics, *, run_id: str | None = None) -> str:
    # Compact, stable format for logs/CI artifacts
    parts: List[str] = []
    parts.append("SIM_SELF_QUALITY_METRICS")
    if run_id is not None:
        parts.append(f"  run_id={run_id}")
    parts.append(f"  total_events={m.total_events}")
    parts.append(f"  executions={m.executions} realized_pnl={m.realized_pnl:.6f}")
    parts.append(f"  triggers: TP={m.tp_triggers} SL={m.sl_triggers}")
    parts.append(f"  symbols_seen={','.join(m.symbols_seen) if m.symbols_seen else 'N/A'}")

    # by_type (sorted for stability)
    if m.by_type:
        bt = ", ".join([f"{k}={m.by_type[k]}" for k in sorted(m.by_type.keys())])
        parts.append(f"  by_type: {bt}")

    if m.warnings:
        parts.append("  warnings:")
        for w in m.warnings:
            parts.append(f"    - {w}")

    return "\n".join(parts)