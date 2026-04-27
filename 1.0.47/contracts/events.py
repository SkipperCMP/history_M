from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import re
from typing import Literal, Optional

from .ids import CorrelationId

Source = Literal["SIM", "REAL", "POLICY", "CORE", "UI", "SYSTEM"]

EVENT_SCHEMA_VERSION_V1 = 1


def _is_iso8601_utc(s: str) -> bool:
    """Canonical timestamp: ISO-8601, tz-aware, UTC (offset 0). Accepts 'Z'."""
    if not isinstance(s, str) or not s:
        return False

    s2 = s
    if s2.endswith("Z"):
        s2 = s2[:-1] + "+00:00"

    # Canon: require 'T' separator to avoid accepting date-only forms.
    if "T" not in s2:
        return False

    try:
        dt = datetime.fromisoformat(s2)
    except Exception:
        return False

    if dt.tzinfo is None:
        return False

    off = dt.utcoffset()
    if off is None:
        return False

    return off.total_seconds() == 0


class EventType(str, Enum):
    """
    Canonical event types.
    Roadmap: PRODUCT_ROADMAP.md
    Notes:
    - This is a domain lexicon. It does NOT grant permission to implement features.
    - Validation is enforced in Event.from_dict.
    """

    SYSTEM_BOOT = "SYSTEM_BOOT"
    SYSTEM_SHUTDOWN = "SYSTEM_SHUTDOWN"
    
    SIM_TICK = "SIM_TICK"
    SIM_OBSERVATION = "SIM_OBSERVATION"
    SIM_STRATEGY_PROPOSAL = "SIM_STRATEGY_PROPOSAL"
    SIM_SCOUT_NOTE = "SIM_SCOUT_NOTE"
    SIM_ORDER = "SIM_ORDER"
    SIM_EXECUTION = "SIM_EXECUTION"
    SIM_POSITION = "SIM_POSITION"
    
    SNAPSHOT_BUILT = "SNAPSHOT_BUILT"

    # 0.5.x: Safety & Risk — Live Consistency Checker (diagnostics-only)
    CONSISTENCY_CHECK = "CONSISTENCY_CHECK"

    # 0.7.x: One Real Strategy — Intent lifecycle (diagnostics-only; no execution).
    REAL_INTENT_CREATED = "REAL_INTENT_CREATED"
    REAL_INTENT_EVALUATED = "REAL_INTENT_EVALUATED"
    REAL_INTENT_CONFIRMED = "REAL_INTENT_CONFIRMED"

    # 0.7.8: execution attempt lifecycle (skeleton; no side-effects).
    REAL_EXECUTION_REQUESTED = "REAL_EXECUTION_REQUESTED"
    REAL_EXECUTION_DECIDED = "REAL_EXECUTION_DECIDED"
    
    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimObservationReasonCode(str, Enum):
    """Canonical reason codes for SIM_OBSERVATION.

    Notes:
    - These are read-only analytical reasons.
    - They MUST NOT represent trade commands.
    - Validation is enforced in Event.from_dict.
    """

    SIM_OBSERVATION_NO_SNAPSHOT = "SIM_OBSERVATION_NO_SNAPSHOT"
    SIM_OBSERVATION_REPLAYED = "SIM_OBSERVATION_REPLAYED"
    SIM_OBSERVATION_OK = "SIM_OBSERVATION_OK"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SystemShutdownReasonCode(str, Enum):
    """Canonical reason codes for SYSTEM_SHUTDOWN.

    Notes:
    - Read-only lifecycle reasons.
    - Validation is enforced in Event.from_dict.
    """

    SYSTEM_SHUTDOWN_REQUESTED = "SYSTEM_SHUTDOWN_REQUESTED"
    SYSTEM_SHUTDOWN_COMPLETED = "SYSTEM_SHUTDOWN_COMPLETED"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_
        
        
class SystemBootReasonCode(str, Enum):
    """Canonical reason codes for SYSTEM_BOOT.

    Notes:
    - These are read-only system lifecycle reasons.
    - Payload carries telemetry (boot_mode/runtime_root_hash/ts_boot_utc).
    - Validation is enforced in Event.from_dict.
    """

    SYSTEM_BOOT_START = "SYSTEM_BOOT_START"
    SYSTEM_BOOT_RESTART = "SYSTEM_BOOT_RESTART"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class BootMode(str, Enum):
    """Canonical boot_mode values for SYSTEM_BOOT payload."""

    HEADLESS_SMOKE = "HEADLESS_SMOKE"
    APP = "APP"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SnapshotBuiltReasonCode(str, Enum):
    """Canonical reason codes for SNAPSHOT_BUILT.

    Notes:
    - These are read-only snapshot lifecycle reasons.
    - Payload carries snapshot telemetry (kind/version/events_count/ts).
    - Validation is enforced in Event.from_dict.
    """

    SNAPSHOT_BUILT_FULL_CYCLE = "SNAPSHOT_BUILT_FULL_CYCLE"
    SNAPSHOT_BUILT_MANUAL = "SNAPSHOT_BUILT_MANUAL"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SnapshotKind(str, Enum):
    """Canonical snapshot_kind values for SNAPSHOT_BUILT payload."""

    STATUS_V1 = "STATUS_V1"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SnapshotVersion(int, Enum):
    """Canonical snapshot_version values for SNAPSHOT_BUILT payload."""

    STATUS_V1 = 1

    @classmethod
    def is_valid(cls, v: int) -> bool:
        return v in cls._value2member_map_


class SystemCorrelationId(str, Enum):
    """Canonical correlation_id values for system scenarios.

    Notes:
    - This is a system-level registry (smoke/sim/build_snapshot).
    - Validation is enforced in Event.from_dict for selected system event types.
    """

    CID_SMOKE_FULL_CYCLE = "CID_SMOKE_FULL_CYCLE"
    CID_SMOKE_APPEND_ONE = "CID_SMOKE_APPEND_ONE"
    CID_SYSTEM_SHUTDOWN = "CID_SYSTEM_SHUTDOWN"
    CID_SIM_TICK = "CID_SIM_TICK"
    CID_SIM_OBSERVATION = "CID_SIM_OBSERVATION"
    CID_SIM_STRATEGY = "CID_SIM_STRATEGY"
    CID_SIM_SCOUT_NOTE = "CID_SIM_SCOUT_NOTE"
    CID_SIM_ORDER = "CID_SIM_ORDER"
    CID_SIM_EXECUTION = "CID_SIM_EXECUTION"
    CID_SIM_POSITION = "CID_SIM_POSITION"
    CID_BUILD_SNAPSHOT = "CID_BUILD_SNAPSHOT"

    # 0.5.x: Safety & Risk — Live Consistency Checker (diagnostics-only)
    CID_CONSISTENCY_CHECK = "CID_CONSISTENCY_CHECK"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimTickReasonCode(str, Enum):
    """Canonical reason codes for SIM_TICK.

    Notes:
    - These are read-only telemetry reasons.
    - Snapshot state is represented in payload (snapshot_state), not in reason_code.
    - Validation is enforced in Event.from_dict.
    """

    SIM_TICK_HEARTBEAT = "SIM_TICK_HEARTBEAT"
    SIM_TICK_TIMER = "SIM_TICK_TIMER"
    SIM_TICK_EXTERNAL = "SIM_TICK_EXTERNAL"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimStrategyProposalReasonCode(str, Enum):
    """Canonical reason codes for SIM_STRATEGY_PROPOSAL.

    Notes:
    - These are read-only analytical signals from Strategy Sandbox (SIM).
    - They MUST NOT represent trade commands or REAL actions.
    - Validation is enforced in Event.from_dict.
    """

    SIM_STRATEGY_PROPOSED = "SIM_STRATEGY_PROPOSED"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimOrderReasonCode(str, Enum):
    """Canonical reason codes for SIM_ORDER (SIM-only).

    Notes:
    - This is SIM-only execution telemetry.
    - It MUST NOT represent REAL commands.
    - Validation is enforced in Event.from_dict.
    """

    SIM_ORDER_CREATED = "SIM_ORDER_CREATED"
    SIM_ORDER_OPEN = "SIM_ORDER_OPEN"
    SIM_ORDER_FILLED = "SIM_ORDER_FILLED"
    SIM_ORDER_REJECTED = "SIM_ORDER_REJECTED"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimExecutionReasonCode(str, Enum):
    """Canonical reason codes for SIM_EXECUTION (SIM-only)."""

    SIM_EXECUTION_FILLED = "SIM_EXECUTION_FILLED"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimPositionReasonCode(str, Enum):
    """Canonical reason codes for SIM_POSITION (SIM-only)."""

    SIM_POSITION_OPENED = "SIM_POSITION_OPENED"
    SIM_POSITION_CLOSED = "SIM_POSITION_CLOSED"
    SIM_POSITION_UPDATED = "SIM_POSITION_UPDATED"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimScoutNoteReasonCode(str, Enum):
    """Canonical reason codes for SIM_SCOUT_NOTE.

    Notes:
    - These are read-only analytical publications from SIM (advisor).
    - They MUST NOT represent trade commands or REAL actions.
    - Validation is enforced in Event.from_dict.
    """

    SIM_SCOUT_NOTE_PUBLISHED = "SIM_SCOUT_NOTE_PUBLISHED"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_
        
        
class SimTickSource(str, Enum):
    """Canonical tick_source values for SIM_TICK payload."""

    SIM = "SIM"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimTickKind(str, Enum):
    """Canonical tick_kind values for SIM_TICK payload."""

    HEARTBEAT = "HEARTBEAT"
    TIMER = "TIMER"
    EXTERNAL = "EXTERNAL"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class SimSnapshotState(str, Enum):
    """Canonical snapshot_state values for SIM payloads."""

    NO_SNAPSHOT = "NO_SNAPSHOT"
    REPLAYED = "REPLAYED"
    OK = "OK"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


class ConsistencyCheckReasonCode(str, Enum):
    """Canonical reason codes for CONSISTENCY_CHECK.

    Notes:
    - Diagnostics-only.
    - Does not imply enforcement.
    - Validation is enforced in Event.from_dict.
    """

    CONSISTENCY_OK = "CONSISTENCY_OK"
    CONSISTENCY_VIOLATION = "CONSISTENCY_VIOLATION"

    @classmethod
    def is_valid(cls, v: str) -> bool:
        return v in cls._value2member_map_


@dataclass(frozen=True)
class Event:
    ts_utc: str
    type: str
    reason_code: str
    source: Source
    correlation_id: str
    why_not: Optional[str] = None
    payload: Optional[dict] = None
    schema_version: int = EVENT_SCHEMA_VERSION_V1

    def to_dict(self) -> dict:
        d = {
            "schema_version": int(self.schema_version),
            "ts_utc": self.ts_utc,
            "type": self.type,
            "reason_code": self.reason_code,
            "source": self.source,
            "correlation_id": self.correlation_id,
            "why_not": self.why_not,
        }
        if self.payload is not None:
            d["payload"] = self.payload
        return d

    @staticmethod
    def rejection_reason(d: object) -> Optional[str]:
        """Return a short, stable reason code for why an event dict is rejected.

        Diagnostics only. Event schema v1 remains unchanged.
        """
        if not isinstance(d, dict):
            return "NOT_DICT"

        v = d.get("schema_version", EVENT_SCHEMA_VERSION_V1)
        try:
            v_int = int(v)
        except Exception:
            return "BAD_SCHEMA_VERSION"
        if v_int != EVENT_SCHEMA_VERSION_V1:
            return "UNSUPPORTED_SCHEMA_VERSION"

        ts_utc = d.get("ts_utc")
        typ = d.get("type")
        reason_code = d.get("reason_code")
        source = d.get("source")
        correlation_id = d.get("correlation_id")

        if not all(isinstance(x, str) and x for x in [ts_utc, typ, reason_code, source, correlation_id]):
            return "MISSING_REQUIRED_FIELDS"

        if not _is_iso8601_utc(ts_utc):
            return "BAD_TS_UTC"

        if not EventType.is_valid(typ):
            return "BAD_EVENT_TYPE"

        if typ == EventType.SYSTEM_SHUTDOWN.value and not SystemShutdownReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        # reason_code validation by type
        if typ == EventType.SYSTEM_BOOT.value and not SystemBootReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.SNAPSHOT_BUILT.value and not SnapshotBuiltReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.CONSISTENCY_CHECK.value and not ConsistencyCheckReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.SIM_TICK.value and not SimTickReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.SIM_ORDER.value and not SimOrderReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.SIM_EXECUTION.value and not SimExecutionReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.SIM_POSITION.value and not SimPositionReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.SIM_SCOUT_NOTE.value and not SimScoutNoteReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"
        if typ == EventType.SIM_STRATEGY_PROPOSAL.value and not SimStrategyProposalReasonCode.is_valid(reason_code):
            return "BAD_REASON_CODE"

        if typ in {
            EventType.SYSTEM_BOOT.value,
            EventType.SNAPSHOT_BUILT.value,
            EventType.SYSTEM_SHUTDOWN.value,
            EventType.CONSISTENCY_CHECK.value,
            EventType.SIM_TICK.value,
            EventType.SIM_OBSERVATION.value,
            EventType.SIM_STRATEGY_PROPOSAL.value,
            EventType.SIM_SCOUT_NOTE.value,
            EventType.SIM_ORDER.value,
            EventType.SIM_EXECUTION.value,
            EventType.SIM_POSITION.value,
        } and not SystemCorrelationId.is_valid(correlation_id):
            return "BAD_CORRELATION_ID"

        expected_source_by_type = {
            EventType.SYSTEM_BOOT.value: "SYSTEM",
            EventType.SNAPSHOT_BUILT.value: "CORE",
            EventType.SYSTEM_SHUTDOWN.value: "SYSTEM",
            EventType.CONSISTENCY_CHECK.value: "CORE",
            EventType.SIM_TICK.value: "SIM",
            EventType.SIM_OBSERVATION.value: "SIM",
            EventType.SIM_STRATEGY_PROPOSAL.value: "SIM",
            EventType.SIM_SCOUT_NOTE.value: "SIM",
            EventType.SIM_ORDER.value: "SIM",
            EventType.SIM_EXECUTION.value: "SIM",
            EventType.SIM_POSITION.value: "SIM",
        }
        exp_src = expected_source_by_type.get(typ)
        if exp_src is not None and source != exp_src:
            return "BAD_SOURCE_MATRIX"

        payload = d.get("payload")
        if payload is not None and not isinstance(payload, dict):
            return "BAD_PAYLOAD_TYPE"

        if typ == EventType.CONSISTENCY_CHECK.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            ok = payload.get("ok")
            issues_count = payload.get("issues_count")
            if not isinstance(ok, bool):
                return "BAD_PAYLOAD_FIELD"
            try:
                int(issues_count)
            except Exception:
                return "BAD_PAYLOAD_FIELD"
        if typ == EventType.SIM_STRATEGY_PROPOSAL.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            strategy_id = payload.get("strategy_id")
            if not (isinstance(strategy_id, str) and strategy_id.strip()):
                return "BAD_PAYLOAD_FIELD"

            strategy_title = payload.get("strategy_title")
            if not (isinstance(strategy_title, str) and strategy_title.strip()):
                return "BAD_PAYLOAD_FIELD"

            symbol = payload.get("symbol")
            if not (isinstance(symbol, str) and symbol.strip()):
                return "BAD_PAYLOAD_FIELD"

            action = payload.get("action")
            if not (isinstance(action, str) and action.strip()):
                return "BAD_PAYLOAD_FIELD"

            proposal_payload = payload.get("proposal_payload")
            if proposal_payload is not None and not isinstance(proposal_payload, dict):
                return "BAD_PAYLOAD_FIELD"
        if typ == EventType.SIM_ORDER.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            order_id = payload.get("order_id")
            symbol = payload.get("symbol")
            side = payload.get("side")
            order_type = payload.get("order_type")
            status = payload.get("status")
            qty = payload.get("qty")
            ts_order_utc = payload.get("ts_order_utc")

            if not (isinstance(order_id, str) and order_id.strip()):
                return "BAD_PAYLOAD_FIELD"
            if not (isinstance(symbol, str) and symbol.strip()):
                return "BAD_PAYLOAD_FIELD"
            if side not in {"BUY", "SELL"}:
                return "BAD_PAYLOAD_FIELD"
            if order_type not in {"MARKET", "LIMIT"}:
                return "BAD_PAYLOAD_FIELD"
            if status not in {"CREATED", "OPEN", "FILLED", "REJECTED"}:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(qty, (int, float)) or float(qty) <= 0:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(ts_order_utc, str) or not _is_iso8601_utc(ts_order_utc):
                return "BAD_PAYLOAD_FIELD"

            limit_price = payload.get("limit_price")
            if order_type == "LIMIT":
                if not isinstance(limit_price, (int, float)):
                    return "BAD_PAYLOAD_FIELD"
            else:
                if limit_price is not None and not isinstance(limit_price, (int, float)):
                    return "BAD_PAYLOAD_FIELD"

        if typ == EventType.SIM_EXECUTION.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            exec_id = payload.get("exec_id")
            order_id = payload.get("order_id")
            symbol = payload.get("symbol")
            side = payload.get("side")
            qty = payload.get("qty")
            price = payload.get("price")
            ts_exec_utc = payload.get("ts_exec_utc")

            if not (isinstance(exec_id, str) and exec_id.strip()):
                return "BAD_PAYLOAD_FIELD"
            if not (isinstance(order_id, str) and order_id.strip()):
                return "BAD_PAYLOAD_FIELD"
            if not (isinstance(symbol, str) and symbol.strip()):
                return "BAD_PAYLOAD_FIELD"
            if side not in {"BUY", "SELL"}:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(qty, (int, float)) or float(qty) <= 0:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(price, (int, float)) or float(price) <= 0:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(ts_exec_utc, str) or not _is_iso8601_utc(ts_exec_utc):
                return "BAD_PAYLOAD_FIELD"

        if typ == EventType.SIM_POSITION.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            position_id = payload.get("position_id")
            symbol = payload.get("symbol")
            state = payload.get("state")
            qty = payload.get("qty")
            avg_price = payload.get("avg_price")
            ts_position_utc = payload.get("ts_position_utc")

            if not (isinstance(position_id, str) and position_id.strip()):
                return "BAD_PAYLOAD_FIELD"
            if not (isinstance(symbol, str) and symbol.strip()):
                return "BAD_PAYLOAD_FIELD"
            if state not in {"OPEN", "CLOSED"}:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(qty, (int, float)) or float(qty) < 0:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(avg_price, (int, float)) or float(avg_price) < 0:
                return "BAD_PAYLOAD_FIELD"
            if not isinstance(ts_position_utc, str) or not _is_iso8601_utc(ts_position_utc):
                return "BAD_PAYLOAD_FIELD"

        # Per-type payload validation
        if typ == EventType.SYSTEM_BOOT.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            boot_mode = payload.get("boot_mode")
            if not BootMode.is_valid(boot_mode):
                return "BAD_PAYLOAD_FIELD"

            runtime_root_hash = payload.get("runtime_root_hash")
            if not isinstance(runtime_root_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{16}", runtime_root_hash):
                return "BAD_PAYLOAD_FIELD"

            ts_boot_utc = payload.get("ts_boot_utc")
            if not isinstance(ts_boot_utc, str) or not _is_iso8601_utc(ts_boot_utc):
                return "BAD_PAYLOAD_FIELD"

        if typ == EventType.SNAPSHOT_BUILT.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            snapshot_kind = payload.get("snapshot_kind")
            if not SnapshotKind.is_valid(snapshot_kind):
                return "BAD_PAYLOAD_FIELD"

            snapshot_version = payload.get("snapshot_version")
            if not isinstance(snapshot_version, int) or not SnapshotVersion.is_valid(snapshot_version):
                return "BAD_PAYLOAD_FIELD"

            expected_version_by_kind = {
                SnapshotKind.STATUS_V1.value: SnapshotVersion.STATUS_V1.value,
            }
            exp_ver = expected_version_by_kind.get(snapshot_kind)
            if exp_ver is None or snapshot_version != exp_ver:
                return "BAD_PAYLOAD_FIELD"

            events_count = payload.get("events_count")
            if not isinstance(events_count, int) or events_count < 0:
                return "BAD_PAYLOAD_FIELD"

            ts_snapshot_utc = payload.get("ts_snapshot_utc")
            if not isinstance(ts_snapshot_utc, str) or not _is_iso8601_utc(ts_snapshot_utc):
                return "BAD_PAYLOAD_FIELD"

        if typ == EventType.SIM_TICK.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int != 1:
                return "BAD_PAYLOAD_VERSION"

            tick_source = payload.get("tick_source")
            if not SimTickSource.is_valid(tick_source):
                return "BAD_PAYLOAD_FIELD"

            tick_kind = payload.get("tick_kind")
            if not SimTickKind.is_valid(tick_kind):
                return "BAD_PAYLOAD_FIELD"

            expected_rc_by_tick_kind = {
                SimTickKind.HEARTBEAT.value: SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
                SimTickKind.TIMER.value: SimTickReasonCode.SIM_TICK_TIMER.value,
                SimTickKind.EXTERNAL.value: SimTickReasonCode.SIM_TICK_EXTERNAL.value,
            }
            exp_rc = expected_rc_by_tick_kind.get(tick_kind)
            if exp_rc is None or reason_code != exp_rc:
                return "BAD_PAYLOAD_FIELD"

            snapshot_state = payload.get("snapshot_state")
            if not SimSnapshotState.is_valid(snapshot_state):
                return "BAD_PAYLOAD_FIELD"

            events_seen = payload.get("events_seen")
            if not isinstance(events_seen, int) or events_seen < 0:
                return "BAD_PAYLOAD_FIELD"

            ts_tick_utc = payload.get("ts_tick_utc")
            if not isinstance(ts_tick_utc, str) or not _is_iso8601_utc(ts_tick_utc):
                return "BAD_PAYLOAD_FIELD"

        if typ == EventType.SIM_OBSERVATION.value:
            if payload is None:
                return "MISSING_PAYLOAD"

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return "BAD_PAYLOAD_VERSION"
            if pv_int not in (1, 2):
                return "BAD_PAYLOAD_VERSION"

            snapshot_state = payload.get("snapshot_state")
            if not SimSnapshotState.is_valid(snapshot_state):
                return "BAD_PAYLOAD_FIELD"

            expected_rc_by_snapshot_state = {
                SimSnapshotState.NO_SNAPSHOT.value: SimObservationReasonCode.SIM_OBSERVATION_NO_SNAPSHOT.value,
                SimSnapshotState.REPLAYED.value: SimObservationReasonCode.SIM_OBSERVATION_REPLAYED.value,
                SimSnapshotState.OK.value: SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            }
            exp_rc = expected_rc_by_snapshot_state.get(snapshot_state)
            if exp_rc is None or reason_code != exp_rc:
                return "BAD_PAYLOAD_FIELD"

            events_seen = payload.get("events_seen")
            if not isinstance(events_seen, int) or events_seen < 0:
                return "BAD_PAYLOAD_FIELD"

            ts_observed_utc = payload.get("ts_observed_utc")
            if not isinstance(ts_observed_utc, str) or not _is_iso8601_utc(ts_observed_utc):
                return "BAD_PAYLOAD_FIELD"

            # Optional v2 fields (compat-mode): must be well-typed if present.
            if pv_int == 2:
                if "latency_ms" in payload:
                    latency_ms = payload.get("latency_ms")
                    if not isinstance(latency_ms, int) or latency_ms < 0:
                        return "BAD_PAYLOAD_FIELD"

                if "symbol" in payload:
                    symbol = payload.get("symbol")
                    if not isinstance(symbol, str) or not symbol.strip():
                        return "BAD_PAYLOAD_FIELD"

                if "price" in payload:
                    price = payload.get("price")
                    if not isinstance(price, (int, float)):
                        return "BAD_PAYLOAD_FIELD"

                if "ohlc" in payload:
                    ohlc = payload.get("ohlc")
                    if not isinstance(ohlc, dict) or not ohlc:
                        return "BAD_PAYLOAD_FIELD"

                if "decision_trace_ref" in payload:
                    decision_trace_ref = payload.get("decision_trace_ref")
                    if not isinstance(decision_trace_ref, str) or not decision_trace_ref.strip():
                        return "BAD_PAYLOAD_FIELD"

        return None

    @staticmethod
    def from_dict(d: dict) -> Optional["Event"]:
        if not isinstance(d, dict):
            return None

        v = d.get("schema_version", EVENT_SCHEMA_VERSION_V1)
        try:
            v_int = int(v)
        except Exception:
            return None
        if v_int != EVENT_SCHEMA_VERSION_V1:
            return None

        ts_utc = d.get("ts_utc")
        typ = d.get("type")
        reason_code = d.get("reason_code")
        source = d.get("source")
        correlation_id = d.get("correlation_id")

        if not all(isinstance(x, str) and x for x in [ts_utc, typ, reason_code, source, correlation_id]):
            return None

        if not _is_iso8601_utc(ts_utc):
            return None

        # Enforce canonical event types (domain lexicon).
        if not EventType.is_valid(typ):
            return None

        # Enforce canonical reason_code for SYSTEM_SHUTDOWN.
        if typ == EventType.SYSTEM_SHUTDOWN.value and not SystemShutdownReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical reason_code for SYSTEM_BOOT.
        if typ == EventType.SYSTEM_BOOT.value and not SystemBootReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical reason_code for SNAPSHOT_BUILT.
        if typ == EventType.SNAPSHOT_BUILT.value and not SnapshotBuiltReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical reason_code for CONSISTENCY_CHECK.
        if typ == EventType.CONSISTENCY_CHECK.value and not ConsistencyCheckReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical reason_code for SIM_TICK.
        if typ == EventType.SIM_TICK.value and not SimTickReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical reason_code for SIM_OBSERVATION.
        if typ == EventType.SIM_OBSERVATION.value and not SimObservationReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical reason_code for SIM_STRATEGY_PROPOSAL.
        if typ == EventType.SIM_STRATEGY_PROPOSAL.value and not SimStrategyProposalReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical reason_code for SIM_SCOUT_NOTE.
        if typ == EventType.SIM_SCOUT_NOTE.value and not SimScoutNoteReasonCode.is_valid(reason_code):
            return None

        # Enforce canonical correlation_id for selected system event types.
        if typ in {
            EventType.SYSTEM_BOOT.value,
            EventType.SNAPSHOT_BUILT.value,
            EventType.SYSTEM_SHUTDOWN.value,
            EventType.CONSISTENCY_CHECK.value,
            EventType.SIM_TICK.value,
            EventType.SIM_OBSERVATION.value,
            EventType.SIM_SCOUT_NOTE.value,
        } and not SystemCorrelationId.is_valid(correlation_id):
            return None

        # Enforce canonical source matrix for selected system event types.
        # NOTE: keep this minimal and explicit for now.
        expected_source_by_type = {
            EventType.SYSTEM_BOOT.value: "SYSTEM",
            EventType.SNAPSHOT_BUILT.value: "CORE",
            EventType.SYSTEM_SHUTDOWN.value: "SYSTEM",
            EventType.CONSISTENCY_CHECK.value: "CORE",
            EventType.SIM_TICK.value: "SIM",
            EventType.SIM_OBSERVATION.value: "SIM",
            EventType.SIM_SCOUT_NOTE.value: "SIM",
        }
        exp_src = expected_source_by_type.get(typ)
        if exp_src is not None and source != exp_src:
            return None

        # payload is optional for most events, but validated if present.
        payload = d.get("payload")
        if payload is not None and not isinstance(payload, dict):
            return None

        if typ == EventType.CONSISTENCY_CHECK.value:
            if payload is None:
                return None
            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return None
            if pv_int != 1:
                return None
            if not isinstance(payload.get("ok"), bool):
                return None
            try:
                int(payload.get("issues_count"))
            except Exception:
                return None
                
        # Enforce SYSTEM_BOOT payload v1 (read-only runtime telemetry schema).
        if typ == EventType.SYSTEM_BOOT.value:
            if payload is None:
                return None

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return None
            if pv_int != 1:
                return None

            boot_mode = payload.get("boot_mode")
            if not BootMode.is_valid(boot_mode):
                return None

            runtime_root_hash = payload.get("runtime_root_hash")
            if not isinstance(runtime_root_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{16}", runtime_root_hash):
                return None

            ts_boot_utc = payload.get("ts_boot_utc")
            if not isinstance(ts_boot_utc, str) or not _is_iso8601_utc(ts_boot_utc):
                return None

        # Enforce SNAPSHOT_BUILT payload v1 (read-only snapshot telemetry schema).
        if typ == EventType.SNAPSHOT_BUILT.value:
            if payload is None:
                return None

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return None
            if pv_int != 1:
                return None

            snapshot_kind = payload.get("snapshot_kind")
            if not SnapshotKind.is_valid(snapshot_kind):
                return None

            snapshot_version = payload.get("snapshot_version")
            if not isinstance(snapshot_version, int) or not SnapshotVersion.is_valid(snapshot_version):
                return None

            # Cross-field rule: STATUS_V1 implies snapshot_version=1.
            expected_version_by_kind = {
                SnapshotKind.STATUS_V1.value: SnapshotVersion.STATUS_V1.value,
            }
            exp_ver = expected_version_by_kind.get(snapshot_kind)
            if exp_ver is None or snapshot_version != exp_ver:
                return None

            events_count = payload.get("events_count")
            if not isinstance(events_count, int) or events_count < 0:
                return None

            ts_snapshot_utc = payload.get("ts_snapshot_utc")
            if not isinstance(ts_snapshot_utc, str) or not _is_iso8601_utc(ts_snapshot_utc):
                return None

        # Enforce SIM_TICK payload v1 (read-only telemetry schema).
        if typ == EventType.SIM_TICK.value:
            if payload is None:
                return None

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return None
            if pv_int != 1:
                return None

            tick_source = payload.get("tick_source")
            if not SimTickSource.is_valid(tick_source):
                return None

            tick_kind = payload.get("tick_kind")
            if not SimTickKind.is_valid(tick_kind):
                return None

            # Cross-field enforcement: tick_kind must match reason_code.
            expected_rc_by_tick_kind = {
                SimTickKind.HEARTBEAT.value: SimTickReasonCode.SIM_TICK_HEARTBEAT.value,
                SimTickKind.TIMER.value: SimTickReasonCode.SIM_TICK_TIMER.value,
                SimTickKind.EXTERNAL.value: SimTickReasonCode.SIM_TICK_EXTERNAL.value,
            }
            exp_rc = expected_rc_by_tick_kind.get(tick_kind)
            if exp_rc is None or reason_code != exp_rc:
                return None

            snapshot_state = payload.get("snapshot_state")
            if not SimSnapshotState.is_valid(snapshot_state):
                return None

            events_seen = payload.get("events_seen")
            if not isinstance(events_seen, int) or events_seen < 0:
                return None

            ts_tick_utc = payload.get("ts_tick_utc")
            if not isinstance(ts_tick_utc, str) or not _is_iso8601_utc(ts_tick_utc):
                return None

        # Enforce SIM_OBSERVATION payload v1/v2 (read-only analytical schema).
        if typ == EventType.SIM_OBSERVATION.value:
            if payload is None:
                return None

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return None
            if pv_int not in {1, 2}:
                return None

            snapshot_state = payload.get("snapshot_state")
            if not SimSnapshotState.is_valid(snapshot_state):
                return None

            # Cross-field enforcement: snapshot_state must match reason_code.
            expected_rc_by_snapshot_state = {
                SimSnapshotState.NO_SNAPSHOT.value: SimObservationReasonCode.SIM_OBSERVATION_NO_SNAPSHOT.value,
                SimSnapshotState.REPLAYED.value: SimObservationReasonCode.SIM_OBSERVATION_REPLAYED.value,
                SimSnapshotState.OK.value: SimObservationReasonCode.SIM_OBSERVATION_OK.value,
            }
            exp_rc = expected_rc_by_snapshot_state.get(snapshot_state)
            if exp_rc is None or reason_code != exp_rc:
                return None

            events_seen = payload.get("events_seen")
            if not isinstance(events_seen, int) or events_seen < 0:
                return None

            ts_observed_utc = payload.get("ts_observed_utc")
            if not isinstance(ts_observed_utc, str) or not _is_iso8601_utc(ts_observed_utc):
                return None

            # v2: optional richer telemetry (read-only)
            if pv_int == 2:
                if "latency_ms" in payload:
                    latency_ms = payload.get("latency_ms")
                    if not isinstance(latency_ms, int) or latency_ms < 0:
                        return None

                if "symbol" in payload:
                    symbol = payload.get("symbol")
                    if not isinstance(symbol, str) or not symbol.strip():
                        return None

                if "decision_trace_ref" in payload:
                    decision_trace_ref = payload.get("decision_trace_ref")
                    if not isinstance(decision_trace_ref, str) or not decision_trace_ref.strip():
                        return None

        # Enforce SIM_SCOUT_NOTE payload v1 (read-only analytical publication).
        if typ == EventType.SIM_SCOUT_NOTE.value:
            if payload is None:
                return None

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return None
            if pv_int != 1:
                return None

            note = payload.get("note")
            if not isinstance(note, dict):
                return None

            timestamp_utc = note.get("timestamp_utc")
            if not isinstance(timestamp_utc, str) or not _is_iso8601_utc(timestamp_utc):
                return None

            scope = note.get("scope")
            if not isinstance(scope, str) or not scope.strip():
                return None

            regime_summary = note.get("regime_summary")
            if not isinstance(regime_summary, str) or not regime_summary.strip():
                return None

            key_metrics_snapshot = note.get("key_metrics_snapshot")
            if not isinstance(key_metrics_snapshot, dict):
                return None

            anomaly_flags = note.get("anomaly_flags")
            if not isinstance(anomaly_flags, list) or not all(isinstance(x, str) and x.strip() for x in anomaly_flags):
                return None

            confidence_level = note.get("confidence_level")
            if not isinstance(confidence_level, int) or not (0 <= confidence_level <= 100):
                return None

            ttl_seconds = note.get("ttl_seconds")
            if not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
                return None

            note_source = note.get("source")
            if not isinstance(note_source, str) or not note_source.strip():
                return None

        if typ == EventType.SIM_STRATEGY_PROPOSAL.value:
            if payload is None:
                return None

            pv = payload.get("payload_version")
            try:
                pv_int = int(pv)
            except Exception:
                return None
            if pv_int != 1:
                return None

            strategy_id = payload.get("strategy_id")
            if not isinstance(strategy_id, str) or not strategy_id:
                return None

            strategy_title = payload.get("strategy_title")
            if not isinstance(strategy_title, str) or not strategy_title:
                return None

            symbol = payload.get("symbol")
            if not isinstance(symbol, str) or not symbol:
                return None

            action = payload.get("action")
            if not isinstance(action, str) or not action:
                return None

            proposal_payload = payload.get("proposal_payload")
            if proposal_payload is not None and not isinstance(proposal_payload, dict):
                return None

        why_not = d.get("why_not")
        if why_not is not None and not isinstance(why_not, str):
            why_not = str(why_not)

        return Event(
            ts_utc=ts_utc,
            type=typ,
            reason_code=reason_code,
            source=source,  # type: ignore[arg-type]
            correlation_id=correlation_id,
            why_not=why_not,
            payload=payload,
            schema_version=v_int,
        )
