from __future__ import annotations


TERMINAL_STRATEGY_STATES = {
    "CLOSED",
    "ERROR_HALT",
}


def is_terminal_strategy_state(state: object) -> bool:
    return str(state or "").strip().upper() in TERMINAL_STRATEGY_STATES