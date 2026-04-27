from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from contracts.events import Event, EventType, SimObservationReasonCode, SimTickReasonCode, SimTickSource, SimTickKind, SystemCorrelationId
from sim.data_sources.market_hints import MarketHintsProvider


@dataclass(frozen=True)
class PassiveSim:
    """
    Passive SIM: read-only consumer of StatusService that emits events.

    Invariants:
    - SIM does NOT control REAL
    - SIM does NOT write snapshots
    - SIM emits events only via Storage.append_event (caller responsibility)
    """

    services: CoreServices
    status: StatusService
    market_hints: MarketHintsProvider | None = None

    def tick(self, kind: str = SimTickKind.HEARTBEAT.value) -> Event:
        snap_res = self.status.get_latest_snapshot()

        now = self.services.clock.now_utc_iso()

        latency_ms: int | None = None
        if snap_res.snapshot is not None:
            try:
                dt_now = datetime.fromisoformat(now)
                dt_snap = datetime.fromisoformat(snap_res.snapshot.ts_utc)
                delta_ms = int((dt_now - dt_snap).total_seconds() * 1000)
                if delta_ms >= 0:
                    latency_ms = delta_ms
            except Exception:
                latency_ms = None

        if snap_res.reason_code == "OK":
            snapshot_state = "OK"
        elif snap_res.reason_code == "REPLAYED":
            snapshot_state = "REPLAYED"
        else:
            snapshot_state = "NO_SNAPSHOT"

        evs = self.status.get_recent_events(limit=200)
        events_seen = len(evs.events)

        payload = {
            "payload_version": 1,
            "tick_source": SimTickSource.SIM.value,
            "tick_kind": kind,
            "snapshot_state": snapshot_state,
            "events_seen": events_seen,
            "ts_tick_utc": now,
        }

        if kind == SimTickKind.TIMER.value:
            rc = SimTickReasonCode.SIM_TICK_TIMER.value
        elif kind == SimTickKind.EXTERNAL.value:
            rc = SimTickReasonCode.SIM_TICK_EXTERNAL.value
        else:
            rc = SimTickReasonCode.SIM_TICK_HEARTBEAT.value

        return Event(
            ts_utc=now,
            type=EventType.SIM_TICK.value,
            reason_code=rc,
            source="SIM",
            correlation_id=SystemCorrelationId.CID_SIM_TICK.value,
            why_not=None,
            payload=payload,
        )

    def observe(self) -> Event:
        """
        Minimal SIM observation (read-only).
        Must NOT be a trade command. Emits SIM_OBSERVATION only.
        """
        snap_res = self.status.get_latest_snapshot()

        if snap_res.reason_code == "OK":
            rc = SimObservationReasonCode.SIM_OBSERVATION_OK.value
        elif snap_res.reason_code == "REPLAYED":
            rc = SimObservationReasonCode.SIM_OBSERVATION_REPLAYED.value
        else:
            rc = SimObservationReasonCode.SIM_OBSERVATION_NO_SNAPSHOT.value

        now = self.services.clock.now_utc_iso()

        latency_ms: int | None = None
        if snap_res.snapshot is not None:
            try:
                now_s = now[:-1] + "+00:00" if now.endswith("Z") else now
                snap_s = snap_res.snapshot.ts_utc
                snap_s = snap_s[:-1] + "+00:00" if snap_s.endswith("Z") else snap_s

                dt_now = datetime.fromisoformat(now_s)
                dt_snap = datetime.fromisoformat(snap_s)

                delta_ms = int((dt_now - dt_snap).total_seconds() * 1000)
                if delta_ms >= 0:
                    latency_ms = delta_ms
            except Exception:
                latency_ms = None

        if snap_res.reason_code == "OK":
            snapshot_state = "OK"
        elif snap_res.reason_code == "REPLAYED":
            snapshot_state = "REPLAYED"
        else:
            snapshot_state = "NO_SNAPSHOT"

        evs = self.status.get_recent_events(limit=200)
        events_seen = len(evs.events)

        payload = {
            "payload_version": 2,
            "snapshot_state": snapshot_state,
            "events_seen": events_seen,
            "ts_observed_utc": now,
        }

        # Optional v2 telemetry (compat-mode)
        if latency_ms is not None:
            payload["latency_ms"] = latency_ms

        # Optional v2 market hints (only if provider exists and returns hints).
        if self.market_hints is not None:
            try:
                hints = self.market_hints.get_hints()
            except Exception:
                hints = None

            if hints is not None:
                if isinstance(hints.symbol, str) and hints.symbol.strip():
                    payload["symbol"] = hints.symbol
                if isinstance(hints.price, (int, float)):
                    payload["price"] = float(hints.price)
                if isinstance(hints.ohlc, dict) and hints.ohlc:
                    payload["ohlc"] = hints.ohlc

        return Event(
            ts_utc=now,
            type=EventType.SIM_OBSERVATION.value,
            reason_code=rc,
            source="SIM",
            correlation_id=SystemCorrelationId.CID_SIM_OBSERVATION.value,
            why_not=None,
            payload=payload,
        )
