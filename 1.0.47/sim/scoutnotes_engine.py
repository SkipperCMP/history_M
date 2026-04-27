from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Optional

from contracts.events import Event, EventType, SimScoutNoteReasonCode, SystemCorrelationId
from contracts.scoutnotes import ScoutNote


def _iso_to_dt_utc(s: str) -> datetime:
    s2 = s
    if s2.endswith("Z"):
        s2 = s2[:-1] + "+00:00"
    return datetime.fromisoformat(s2)


@dataclass
class ScoutNotesHygiene:
    """Hygiene layer for ScoutNotes.

    Rules:
    - TTL: expired notes are suppressed
    - Dedupe: repeated notes (same fingerprint) within a window are suppressed
    - Anti-spam: cap notes per cycle
    """

    dedupe_window_seconds: int = 30
    max_notes_per_cycle: int = 5

    # fingerprint -> last_seen_utc iso
    _seen: Dict[str, str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self._seen is None:
            self._seen = {}

    def _purge(self, *, now_utc: str) -> None:
        now_dt = _iso_to_dt_utc(now_utc)
        keep: Dict[str, str] = {}
        for fp, ts in self._seen.items():
            try:
                dt = _iso_to_dt_utc(ts)
            except Exception:
                continue
            if (now_dt - dt).total_seconds() <= float(self.dedupe_window_seconds):
                keep[fp] = ts
        self._seen = keep

    def filter(self, *, now_utc: str, notes: Iterable[ScoutNote]) -> List[ScoutNote]:
        self._purge(now_utc=now_utc)

        out: List[ScoutNote] = []
        for n in notes:
            if n.is_expired(now_utc=now_utc):
                continue

            fp = n.fingerprint()
            if fp in self._seen:
                continue

            out.append(n)
            self._seen[fp] = now_utc

            if len(out) >= int(self.max_notes_per_cycle):
                break

        return out


@dataclass
class ScoutNotesEngine:
    """SIM-only advisor producing ScoutNotes from SIM_OBSERVATION payload."""

    hygiene: ScoutNotesHygiene

    @classmethod
    def default(cls) -> "ScoutNotesEngine":
        return cls(hygiene=ScoutNotesHygiene())

    def generate(self, *, now_utc: str, sim_observation: Optional[dict]) -> List[ScoutNote]:
        if not isinstance(sim_observation, dict):
            return []

        snapshot_state = sim_observation.get("snapshot_state")
        events_seen = sim_observation.get("events_seen")
        latency_ms = sim_observation.get("latency_ms")
        symbol = sim_observation.get("symbol")
        price = sim_observation.get("price")

        scope = symbol if isinstance(symbol, str) and symbol.strip() else "GLOBAL"

        anomaly_flags: List[str] = []
        if snapshot_state != "OK":
            anomaly_flags.append("snapshot_not_ok")
        if isinstance(latency_ms, int) and latency_ms >= 5000:
            anomaly_flags.append("high_latency")
        if not isinstance(price, (int, float)):
            anomaly_flags.append("no_price")

        if snapshot_state == "OK":
            confidence = 80
        elif snapshot_state == "REPLAYED":
            confidence = 50
        else:
            confidence = 20

        regime_summary = f"snapshot={snapshot_state}, latency_ms={latency_ms if isinstance(latency_ms, int) else 'n/a'}"

        key_metrics_snapshot = {
            "snapshot_state": snapshot_state,
            "events_seen": events_seen,
        }
        if isinstance(latency_ms, int):
            key_metrics_snapshot["latency_ms"] = latency_ms
        if isinstance(price, (int, float)):
            key_metrics_snapshot["price"] = float(price)

        ttl_seconds = 60

        note = ScoutNote(
            timestamp_utc=now_utc,
            scope=scope,
            regime_summary=regime_summary,
            key_metrics_snapshot=key_metrics_snapshot,
            anomaly_flags=anomaly_flags,
            confidence_level=confidence,
            ttl_seconds=ttl_seconds,
            source="SIM_ADVISOR",
        )

        return self.hygiene.filter(now_utc=now_utc, notes=[note])

    def to_events(self, *, now_utc: str, sim_observation: Optional[dict]) -> List[Event]:
        out: List[Event] = []
        for n in self.generate(now_utc=now_utc, sim_observation=sim_observation):
            out.append(
                Event(
                    ts_utc=now_utc,
                    type=EventType.SIM_SCOUT_NOTE.value,
                    reason_code=SimScoutNoteReasonCode.SIM_SCOUT_NOTE_PUBLISHED.value,
                    source="SIM",
                    correlation_id=SystemCorrelationId.CID_SIM_SCOUT_NOTE.value,
                    why_not=None,
                    payload={
                        "payload_version": 1,
                        "note": n.to_dict(),
                    },
                )
            )
        return out