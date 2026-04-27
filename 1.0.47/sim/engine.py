from __future__ import annotations

from dataclasses import dataclass
from typing import List

from contracts.events import (
    Event,
    EventType,
    SimStrategyProposalReasonCode,
    SystemCorrelationId,
)
from contracts.sim import SimProposal

from sim.strategies.default_registry import build_default_registry_v030


def _proposal_to_event(*, now_utc: str, strategy_id: str, strategy_title: str, p: SimProposal) -> Event:
    return Event(
        ts_utc=now_utc,
        type=EventType.SIM_STRATEGY_PROPOSAL.value,
        reason_code=SimStrategyProposalReasonCode.SIM_STRATEGY_PROPOSED.value,
        source="SIM",
        correlation_id=SystemCorrelationId.CID_SIM_STRATEGY.value,
        why_not=None,
        payload={
            "payload_version": 1,
            "strategy_id": strategy_id,
            "strategy_title": strategy_title,
            "symbol": p.symbol,
            "action": p.action,
            "proposal_payload": dict(p.payload or {}),
            "ts_proposal_utc": p.ts_utc,
        },
    )


def run_strategy_sandbox(*, now_utc: str, strategy_id: str = "noop", sim_observation: dict | None = None) -> List[Event]:
    """Run Strategy Sandbox once and emit SIM events for proposals (read-only).

    0.3.1: wires registry + strategy execution surface. Default strategy is noop.
    No REAL interaction, no snapshots, no policy bypass.
    """
    reg = build_default_registry_v030()
    spec = reg.get(strategy_id)
    strat = spec.factory()

    # 0.3.5: optional observation-driven strategies.
    if sim_observation is not None and hasattr(strat, "propose_with_observation"):
        proposals = list(strat.propose_with_observation(sim_observation))  # type: ignore[attr-defined]
    else:
        proposals = list(strat.propose())

    out: List[Event] = []

    for p in proposals:
        out.append(_proposal_to_event(now_utc=now_utc, strategy_id=spec.id, strategy_title=spec.title, p=p))
    return out


import hashlib


def _id(prefix: str, *parts: str) -> str:
    h = hashlib.sha1("|".join([prefix, *parts]).encode("utf-8")).hexdigest()
    return f"{prefix}_{h[:12]}"


@dataclass
class SimExecutionState:
    """
    SIM-only execution state (in-memory).

    Purpose:
    - Persist position + attached TPSL across multiple ticks within a single SIM run (e.g. headless_smoke sim_pulse).
    - No snapshots, no REAL side effects.

    Current scope:
    - LONG-only position model.
    - TP/SL + step-trailing SL + dynamic SL.
    """

    symbol: str = ""
    pos_qty: float = 0.0
    pos_avg: float = 0.0

    # TPSL attachments (LONG-only)
    tp_price: float | None = None
    sl_price: float | None = None

    # Trailing (LONG-only)
    trailing_step: float | None = None          # price step to advance trailing logic
    trailing_offset: float | None = None        # distance below high watermark
    high_watermark: float | None = None         # best seen price while in position

    # Dynamic SL: sl = max(sl, price*(1-dynamic_sl_pct))
    dynamic_sl_pct: float | None = None

    def reset_tpsl(self) -> None:
        self.tp_price = None
        self.sl_price = None
        self.trailing_step = None
        self.trailing_offset = None
        self.high_watermark = None
        self.dynamic_sl_pct = None

    def reset_all(self) -> None:
        self.symbol = ""
        self.pos_qty = 0.0
        self.pos_avg = 0.0
        self.reset_tpsl()

def bootstrap_tpsl(
    st: SimExecutionState,
    *,
    entry_price: float,
    tp_pct: float | None = None,
    sl_pct: float | None = None,
    trailing_step: float | None = None,
    trailing_offset: float | None = None,
    dynamic_sl_pct: float | None = None,
) -> None:
    """SIM-only TPSL bootstrap: attach TP/SL/trailing/dynamic from entry price if not set.

    Rules:
    - Does nothing if no open position.
    - Never overrides already set tp_price/sl_price/trailing/dynamic fields.
    """
    if st.pos_qty <= 1e-9:
        return

    ep = float(entry_price)
    if ep <= 0:
        return

    if tp_pct is not None and st.tp_price is None:
        v = float(tp_pct)
        if v > 0:
            st.tp_price = ep * (1.0 + v)

    if sl_pct is not None and st.sl_price is None:
        v = float(sl_pct)
        if v > 0:
            st.sl_price = ep * (1.0 - v)

    if trailing_step is not None and st.trailing_step is None:
        v = float(trailing_step)
        if v > 0:
            st.trailing_step = v

    if trailing_offset is not None and st.trailing_offset is None:
        v = float(trailing_offset)
        if v > 0:
            st.trailing_offset = v

    if dynamic_sl_pct is not None and st.dynamic_sl_pct is None:
        v = float(dynamic_sl_pct)
        if 0.0 < v < 1.0:
            st.dynamic_sl_pct = v

def build_scenario_proposals(
    *,
    now_utc: str,
    scenario: str,
    symbol: str = "BTCUSDT",
    qty: float = 1.0,
    order_type: str = "MARKET",
    limit_price: float | None = None,
) -> List[Event]:
    """Build executable SIM scenarios as proposal events (SIM-only).

    Scenarios:
      - buy        -> BUY
      - close      -> CLOSE
      - panic_sell -> PANIC_SELL

    Output is SIM_STRATEGY_PROPOSAL events (payload_version=1), compatible with simulate_execution_from_proposals.
    """
    scenario_norm = (scenario or "").strip().lower()
    action_map = {
        "buy": "BUY",
        "close": "CLOSE",
        "panic_sell": "PANIC_SELL",
    }
    if scenario_norm not in action_map:
        return []

    try:
        qty_f = float(qty)
    except Exception:
        qty_f = 1.0
    if qty_f <= 0:
        qty_f = 1.0

    ot = str(order_type or "MARKET").upper()
    if ot not in {"MARKET", "LIMIT"}:
        ot = "MARKET"

    payload: dict = {"order_type": ot, "qty": qty_f}
    if ot == "LIMIT":
        if isinstance(limit_price, (int, float)):
            payload["limit_price"] = float(limit_price)

    return [
        Event(
            ts_utc=now_utc,
            type=EventType.SIM_STRATEGY_PROPOSAL.value,
            reason_code=SimStrategyProposalReasonCode.SIM_STRATEGY_PROPOSED.value,
            source="SIM",
            correlation_id=SystemCorrelationId.CID_SIM_STRATEGY.value,
            why_not=None,
            payload={
                "payload_version": 1,
                "strategy_id": "scenario",
                "strategy_title": "Scenario (SIM-only)",
                "symbol": symbol,
                "action": action_map[scenario_norm],
                "proposal_payload": payload,
                "ts_proposal_utc": now_utc,
            },
        )
    ]


def simulate_execution_from_proposals(
    *,
    now_utc: str,
    sim_observation: dict | None,
    proposal_events: List[Event],
    state: SimExecutionState | None = None,
    fidelity: str = "low",
    replay_hash: str | None = None,
    tick_index: int = 0,
) -> List[Event]:
    """
    0.3.17: SIM-only stateless execution engine (market/limit).

    Inputs:
    - SIM_STRATEGY_PROPOSAL events (read-only signals)
    - SIM_OBSERVATION payload v2 with optional market hints (price, symbol)

    Output:
    - SIM_ORDER / SIM_EXECUTION / SIM_POSITION events (SIM-only telemetry)
    """
    from contracts.events import (
        EventType,
        SimOrderReasonCode,
        SimExecutionReasonCode,
        SimPositionReasonCode,
        SystemCorrelationId,
    )

    # Market context (SIM-only)
    price: float | None = None
    if isinstance(sim_observation, dict):
        if int(sim_observation.get("payload_version", 0)) == 2 and isinstance(sim_observation.get("price"), (int, float)):
            price = float(sim_observation.get("price"))

    st = state if state is not None else SimExecutionState()

    # Position model (stateful if state is provided)
    pos_qty: float = float(st.pos_qty)
    pos_avg: float = float(st.pos_avg)
    pos_symbol: str | None = st.symbol or None

    out: List[Event] = []

    order_seq: int = 0
    tpsl_seq: int = 0
    
    def emit_position(symbol: str, *, state: str, rc: str) -> None:
        nonlocal pos_symbol
        pos_symbol = symbol

        # Sync back to state holder (if used)
        st.symbol = symbol
        st.pos_qty = float(pos_qty)
        st.pos_avg = float(pos_avg)
        out.append(
            Event(
                ts_utc=now_utc,
                type=EventType.SIM_POSITION.value,
                reason_code=rc,
                source="SIM",
                correlation_id=SystemCorrelationId.CID_SIM_POSITION.value,
                why_not=None,
                payload={
                    "payload_version": 1,
                    "position_id": _id("pos", symbol),
                    "symbol": symbol,
                    "state": state,
                    "qty": float(pos_qty),
                    "avg_price": float(pos_avg),
                    "ts_position_utc": now_utc,
                },
            )
        )

    for ev in proposal_events:
        if ev.type != EventType.SIM_STRATEGY_PROPOSAL.value:
            continue
        p = ev.payload if isinstance(ev.payload, dict) else None
        if p is None:
            continue

        symbol = p.get("symbol")
        action = p.get("action")
        proposal_payload = p.get("proposal_payload")
        if not isinstance(symbol, str) or not symbol.strip():
            continue
        if not isinstance(action, str) or not action.strip():
            continue
        if proposal_payload is None or not isinstance(proposal_payload, dict):
            proposal_payload = {}

        # Map sandbox actions & scenarios -> SIM order intent
        if action not in {"SIM_OPEN", "SIM_CLOSE", "SIM_PANIC_SELL", "BUY", "CLOSE", "PANIC_SELL"}:
            continue

        is_buy = action in {"SIM_OPEN", "BUY"}
        is_panic = action in {"SIM_PANIC_SELL", "PANIC_SELL"}

        side = "BUY" if is_buy else "SELL"

        # Panic sell is always MARKET in SIM scenarios (simple & deterministic).
        order_type = str(proposal_payload.get("order_type", "MARKET")).upper()
        if order_type not in {"MARKET", "LIMIT"}:
            order_type = "MARKET"
        if is_panic:
            order_type = "MARKET"

        # Qty semantics:
        # - BUY/CLOSE: qty from payload (default 1.0)
        # - PANIC_SELL: qty defaults to ALL (pos_qty) if not provided
        qty_raw = proposal_payload.get("qty", None if is_panic else 1.0)
        try:
            qty = float(qty_raw) if qty_raw is not None else 0.0
        except Exception:
            qty = 0.0 if is_panic else 1.0

        if is_panic and qty <= 0:
            qty = float(pos_qty)

        if qty <= 0 and not is_panic:
            qty = 1.0

        limit_price: float | None = None
        if order_type == "LIMIT":
            lp = proposal_payload.get("limit_price")
            if isinstance(lp, (int, float)):
                limit_price = float(lp)

        order_id = _id(
            "ord",
            (replay_hash or now_utc),
            str(int(tick_index)),
            str(order_seq),
            symbol,
            action,
            order_type,
            str(qty),
            str(limit_price),
        )
        order_seq += 1

        # Attach TPSL parameters on entry (LONG-only).
        # Allowed keys in proposal_payload:
        # - tp_price: float
        # - sl_price: float
        # - trailing_step: float
        # - trailing_offset: float
        # - dynamic_sl_pct: float (0..1)
        if side == "BUY":
            tp = proposal_payload.get("tp_price")
            sl = proposal_payload.get("sl_price")
            ts = proposal_payload.get("trailing_step")
            to = proposal_payload.get("trailing_offset")
            dsp = proposal_payload.get("dynamic_sl_pct")

            if isinstance(tp, (int, float)) and float(tp) > 0:
                st.tp_price = float(tp)
            if isinstance(sl, (int, float)) and float(sl) > 0:
                st.sl_price = float(sl)

            if isinstance(ts, (int, float)) and float(ts) > 0:
                st.trailing_step = float(ts)
            if isinstance(to, (int, float)) and float(to) > 0:
                st.trailing_offset = float(to)

            if isinstance(dsp, (int, float)):
                v = float(dsp)
                if 0.0 < v < 1.0:
                    st.dynamic_sl_pct = v

        # Validate minimal conditions
        why_not: str | None = None
        status: str = "CREATED"
        
        if is_panic and pos_qty <= 1e-9:
            status = "REJECTED"
            why_not = "NO_POSITION"

        if order_type == "MARKET":
            if status == "REJECTED":
                # Preserve earlier rejection (e.g. PANIC_SELL without position).
                pass
            elif price is None or price <= 0:
                status = "REJECTED"
                why_not = "NO_PRICE"
            else:
                # MARKET in SIM is immediate fill at observed price (SIM-only telemetry).
                status = "FILLED"
        else:
            if limit_price is None or limit_price <= 0:
                status = "REJECTED"
                why_not = "NO_LIMIT_PRICE"
            elif price is None or price <= 0:
                status = "REJECTED"
                why_not = "NO_PRICE"
            else:
                # Evaluate fill condition
                if side == "BUY":
                    status = "FILLED" if price <= limit_price else "OPEN"
                else:
                    status = "FILLED" if price >= limit_price else "OPEN"

        rc = {
            "CREATED": SimOrderReasonCode.SIM_ORDER_CREATED.value,
            "OPEN": SimOrderReasonCode.SIM_ORDER_OPEN.value,
            "FILLED": SimOrderReasonCode.SIM_ORDER_FILLED.value,
            "REJECTED": SimOrderReasonCode.SIM_ORDER_REJECTED.value,
        }[status]

        out.append(
            Event(
                ts_utc=now_utc,
                type=EventType.SIM_ORDER.value,
                reason_code=rc,
                source="SIM",
                correlation_id=SystemCorrelationId.CID_SIM_ORDER.value,
                why_not=why_not,
                payload={
                    "payload_version": 1,
                    "order_id": order_id,
                    "symbol": symbol,
                    "side": side,
                    "order_type": order_type,
                    "status": status,
                    "qty": float(qty),
                    "limit_price": float(limit_price) if isinstance(limit_price, (int, float)) else None,
                    "ts_order_utc": now_utc,
                },
            )
        )

        if status != "FILLED":
            continue

        # Position constraints (single-step)
        from sim.fidelity import compute_fill_price, normalize_sim_fidelity

        mid_price = float(price) if isinstance(price, (int, float)) else 0.0
        if mid_price <= 0:
            continue

        fill_price = compute_fill_price(
            fidelity=normalize_sim_fidelity(fidelity),
            mid_price=mid_price,
            side=side,
            order_id=order_id,
            limit_price=limit_price,
        )
        if fill_price <= 0:
            continue

        if side == "SELL" and qty > pos_qty + 1e-9:
            # Reject SELL that exceeds current position in this stateless step.
            # (We already emitted SIM_ORDER FILLED; keep execution consistent by not emitting an execution.)
            continue

        exec_id = _id("exe", order_id)

        out.append(
            Event(
                ts_utc=now_utc,
                type=EventType.SIM_EXECUTION.value,
                reason_code=SimExecutionReasonCode.SIM_EXECUTION_FILLED.value,
                source="SIM",
                correlation_id=SystemCorrelationId.CID_SIM_EXECUTION.value,
                why_not=None,
                payload={
                    "payload_version": 1,
                    "exec_id": exec_id,
                    "order_id": order_id,
                    "symbol": symbol,
                    "side": side,
                    "qty": float(qty),
                    "price": float(fill_price),
                    "ts_exec_utc": now_utc,
                },
            )
        )

        # Update position
        if side == "BUY":
            new_qty = pos_qty + qty
            if new_qty > 0:
                pos_avg = (pos_avg * pos_qty + fill_price * qty) / new_qty if pos_qty > 0 else fill_price
            pos_qty = new_qty

            # Initialize/update trailing watermark on entry/update.
            if st.high_watermark is None or fill_price > float(st.high_watermark):
                st.high_watermark = float(fill_price)

            emit_position(
                symbol,
                state="OPEN",
                rc=SimPositionReasonCode.SIM_POSITION_OPENED.value if pos_qty == qty else SimPositionReasonCode.SIM_POSITION_UPDATED.value,
            )
        else:
            pos_qty = max(0.0, pos_qty - qty)
            if pos_qty <= 1e-9:
                pos_qty = 0.0
                pos_avg = 0.0
                st.reset_all()
                emit_position(symbol, state="CLOSED", rc=SimPositionReasonCode.SIM_POSITION_CLOSED.value)
            else:
                emit_position(symbol, state="OPEN", rc=SimPositionReasonCode.SIM_POSITION_UPDATED.value)

    # TPSL evaluation (LONG-only), triggered by current observed price.
    # Runs after proposals to allow "entry then evaluate" in same tick if needed.
    if pos_qty > 1e-9 and isinstance(price, (int, float)) and float(price) > 0:
        p_now = float(price)

        # Maintain high watermark for trailing.
        if st.high_watermark is None or p_now > float(st.high_watermark):
            st.high_watermark = p_now

        # Dynamic SL: pull SL up as price increases.
        if st.dynamic_sl_pct is not None:
            dyn_sl = p_now * (1.0 - float(st.dynamic_sl_pct))
            if st.sl_price is None or dyn_sl > float(st.sl_price):
                st.sl_price = float(dyn_sl)

        # Step-trailing: if price advanced enough, pull SL to (high_watermark - trailing_offset).
        if st.trailing_step is not None and st.high_watermark is not None:
            step = float(st.trailing_step)
            if step > 0:
                # Use offset if provided, otherwise fall back to step.
                offset = float(st.trailing_offset) if st.trailing_offset is not None else step
                if offset > 0:
                    trail_sl = float(st.high_watermark) - offset
                    if st.sl_price is None or trail_sl > float(st.sl_price):
                        st.sl_price = float(trail_sl)

        trigger: str | None = None
        if st.tp_price is not None and p_now >= float(st.tp_price):
            trigger = "TP"
        if trigger is None and st.sl_price is not None and p_now <= float(st.sl_price):
            trigger = "SL"

        if trigger is not None:
            # Create a SIM SELL MARKET to close ALL position (TPSL-triggered).
            close_qty = float(pos_qty)
            order_id = _id(
                "ord",
                (replay_hash or now_utc),
                str(int(tick_index)),
                "TPSL",
                trigger,
                str(tpsl_seq),
                pos_symbol or "SYM",
                "MARKET",
                str(close_qty),
            )
            tpsl_seq += 1
            exec_id = _id("exe", order_id)

            out.append(
                Event(
                    ts_utc=now_utc,
                    type=EventType.SIM_ORDER.value,
                    reason_code=SimOrderReasonCode.SIM_ORDER_FILLED.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_ORDER.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "order_id": order_id,
                        "symbol": pos_symbol or "UNKNOWN",
                        "side": "SELL",
                        "order_type": "MARKET",
                        "status": "FILLED",
                        "qty": float(close_qty),
                        "limit_price": None,
                        "ts_order_utc": now_utc,
                        "trigger": trigger,
                    },
                )
            )
            out.append(
                Event(
                    ts_utc=now_utc,
                    type=EventType.SIM_EXECUTION.value,
                    reason_code=SimExecutionReasonCode.SIM_EXECUTION_FILLED.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_EXECUTION.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "exec_id": exec_id,
                        "order_id": order_id,
                        "symbol": pos_symbol or "UNKNOWN",
                        "side": "SELL",
                        "qty": float(close_qty),
                        "price": float(p_now),
                        "ts_exec_utc": now_utc,
                        "trigger": trigger,
                    },
                )
            )

            pos_qty = 0.0
            pos_avg = 0.0
            st.reset_all()
            emit_position(pos_symbol or "UNKNOWN", state="CLOSED", rc=SimPositionReasonCode.SIM_POSITION_CLOSED.value)

    return out