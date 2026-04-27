from __future__ import annotations

from typing import Dict, Set


ROCKET2_STATE_IDLE = "IDLE"
ROCKET2_STATE_TRIPLE_FORMED = "TRIPLE_FORMED"
ROCKET2_STATE_ENTERING = "ENTERING"
ROCKET2_STATE_ACTIVE = "ACTIVE"
ROCKET2_STATE_RESTORE_PENDING = "RESTORE_PENDING"
ROCKET2_STATE_REPLACE_PENDING = "REPLACE_PENDING"
ROCKET2_STATE_CONTROLLED_CLOSE = "CONTROLLED_CLOSE"
ROCKET2_STATE_CLOSED = "CLOSED"
ROCKET2_STATE_ERROR_HALT = "ERROR_HALT"


ROCKET2_DEFAULT_TARGET_WEIGHTS = {
    "rocket": 0.20,
    "anchor_a": 0.40,
    "anchor_b": 0.40,
}


ROCKET2_TERMINAL_STATES: Set[str] = {
    ROCKET2_STATE_CLOSED,
    ROCKET2_STATE_ERROR_HALT,
}


ROCKET2_ALLOWED_TRANSITIONS: Dict[str, Set[str]] = {
    ROCKET2_STATE_IDLE: {
        ROCKET2_STATE_TRIPLE_FORMED,
        ROCKET2_STATE_ERROR_HALT,
    },
    ROCKET2_STATE_TRIPLE_FORMED: {
        ROCKET2_STATE_ENTERING,
        ROCKET2_STATE_IDLE,
        ROCKET2_STATE_ERROR_HALT,
    },
    ROCKET2_STATE_ENTERING: {
        ROCKET2_STATE_ACTIVE,
        ROCKET2_STATE_IDLE,
        ROCKET2_STATE_CONTROLLED_CLOSE,
        ROCKET2_STATE_ERROR_HALT,
    },
    ROCKET2_STATE_ACTIVE: {
        ROCKET2_STATE_RESTORE_PENDING,
        ROCKET2_STATE_REPLACE_PENDING,
        ROCKET2_STATE_CONTROLLED_CLOSE,
        ROCKET2_STATE_ERROR_HALT,
    },
    ROCKET2_STATE_RESTORE_PENDING: {
        ROCKET2_STATE_ACTIVE,
        ROCKET2_STATE_REPLACE_PENDING,
        ROCKET2_STATE_CONTROLLED_CLOSE,
        ROCKET2_STATE_ERROR_HALT,
    },
    ROCKET2_STATE_REPLACE_PENDING: {
        ROCKET2_STATE_ACTIVE,
        ROCKET2_STATE_CONTROLLED_CLOSE,
        ROCKET2_STATE_ERROR_HALT,
    },
    ROCKET2_STATE_CONTROLLED_CLOSE: {
        ROCKET2_STATE_CLOSED,
        ROCKET2_STATE_ERROR_HALT,
    },
    ROCKET2_STATE_CLOSED: set(),
    ROCKET2_STATE_ERROR_HALT: set(),
}


def can_transition(from_state: str, to_state: str) -> bool:
    src = str(from_state or "").strip().upper()
    dst = str(to_state or "").strip().upper()
    if not src or not dst:
        return False
    if src == dst:
        return True
    return dst in ROCKET2_ALLOWED_TRANSITIONS.get(src, set())


def require_transition(from_state: str, to_state: str) -> None:
    if not can_transition(from_state, to_state):
        raise ValueError(f"ROCKET2_INVALID_TRANSITION: {from_state!r} -> {to_state!r}")


def infer_target_state(action: str) -> str:
    act = str(action or "").strip().upper()
    if act == "OPEN":
        return ROCKET2_STATE_ENTERING
    if act == "MANAGE":
        return ROCKET2_STATE_ACTIVE
    if act == "RESTORE":
        return ROCKET2_STATE_RESTORE_PENDING
    if act == "REPLACE":
        return ROCKET2_STATE_REPLACE_PENDING
    if act in {"CLOSE", "CONTROLLED_CLOSE"}:
        return ROCKET2_STATE_CONTROLLED_CLOSE
    raise ValueError(f"ROCKET2_UNSUPPORTED_ACTION: {action!r}")