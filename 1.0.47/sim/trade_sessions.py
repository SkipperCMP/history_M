from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Iterable, List

from contracts.events import Event


@dataclass(frozen=True)
class TradeSession:
    """Trade session derived from SIM event stream (SIM-only).

    Definition (0.4.11):
    - Session starts at SIM_POSITION with payload.state == 'OPEN'.
    - Session ends at SIM_POSITION with payload.state == 'CLOSED'.
    - Session realized_pnl is computed from SIM_EXECUTION cashflows within the session window.
    """

    session_id: str
    session_index: int
    symbol: str
    ts_start_utc: str
    ts_end_utc: str
    event_index_start: int
    event_index_end: int
    total_events: int
    event_type_sequence_hash: str
    realized_pnl: float
    closed_by: str

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "session_index": int(self.session_index),
            "symbol": self.symbol,
            "ts_start_utc": self.ts_start_utc,
            "ts_end_utc": self.ts_end_utc,
            "event_index_start": int(self.event_index_start),
            "event_index_end": int(self.event_index_end),
            "total_events": int(self.total_events),
            "event_type_sequence_hash": self.event_type_sequence_hash,
            "realized_pnl": float(self.realized_pnl),
            "closed_by": self.closed_by,
        }


def _seq_hash(events: List[Event]) -> str:
    s = "|".join([e.type for e in events])
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def _session_id(*, run_id: str, replay_hash: str, idx: int, symbol: str) -> str:
    base = f"{run_id}|{replay_hash}|session|{idx}|{symbol}".encode("utf-8")
    return "sess_" + hashlib.sha1(base).hexdigest()[:12]


def _realized_pnl(events: List[Event]) -> float:
    pnl = 0.0
    for ev in events:
        if ev.type != "SIM_EXECUTION":
            continue
        p = ev.payload if isinstance(ev.payload, dict) else None
        if not p:
            continue
        side = p.get("side")
        try:
            qty = float(p.get("qty") or 0.0)
            price = float(p.get("price") or 0.0)
        except Exception:
            continue
        if qty <= 0 or price <= 0:
            continue
        if side == "BUY":
            pnl -= qty * price
        elif side == "SELL":
            pnl += qty * price
    return float(pnl)


def _closed_by(events: List[Event]) -> str:
    # Prefer TPSL triggers if present.
    for ev in reversed(events):
        if ev.type != "SIM_ORDER":
            continue
        p = ev.payload if isinstance(ev.payload, dict) else None
        trig = (p or {}).get("trigger")
        if trig in {"TP", "SL"}:
            return str(trig)
    return "MANUAL"


def build_trade_sessions(
    events: Iterable[Event],
    *,
    run_id: str,
    replay_hash: str,
) -> List[TradeSession]:
    """Build trade sessions for a run from the event stream."""

    evs = list(events)
    out: List[TradeSession] = []

    in_session = False
    start_i = -1
    start_ts = ""
    symbol = ""
    sess_idx = 0

    for i, ev in enumerate(evs):
        if ev.type != "SIM_POSITION":
            continue
        p = ev.payload if isinstance(ev.payload, dict) else None
        if not p:
            continue
        st = p.get("state")
        sym = p.get("symbol")
        if not isinstance(st, str) or not isinstance(sym, str) or not sym.strip():
            continue

        if not in_session and st == "OPEN":
            in_session = True
            start_i = i
            start_ts = ev.ts_utc
            symbol = sym.strip()
            continue

        if in_session and st == "CLOSED":
            end_i = i
            end_ts = ev.ts_utc
            window = evs[start_i : end_i + 1]

            out.append(
                TradeSession(
                    session_id=_session_id(run_id=run_id, replay_hash=replay_hash, idx=sess_idx, symbol=symbol),
                    session_index=int(sess_idx),
                    symbol=symbol,
                    ts_start_utc=start_ts,
                    ts_end_utc=end_ts,
                    event_index_start=int(start_i),
                    event_index_end=int(end_i),
                    total_events=int(len(window)),
                    event_type_sequence_hash=_seq_hash(window),
                    realized_pnl=_realized_pnl(window),
                    closed_by=_closed_by(window),
                )
            )

            sess_idx += 1
            in_session = False
            start_i = -1
            start_ts = ""
            symbol = ""

    return out


def sessions_manifest_hash(sessions: List[TradeSession]) -> str:
    """Stable sha256 hash over sessions JSON lines (sorted keys)."""

    h = hashlib.sha256()
    for s in sessions:
        line = json.dumps(s.to_dict(), ensure_ascii=False, sort_keys=True)
        h.update((line + "\n").encode("utf-8"))
    return h.hexdigest()