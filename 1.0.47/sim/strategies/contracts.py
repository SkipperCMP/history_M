from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable, FrozenSet, List, Protocol

from contracts.policy import CAPABILITY_MATRIX_V2
from contracts.sim import SimProposal


# 0.3.0: Strategy Sandbox (SIM) — minimal deterministic contracts.
# A strategy must be explainable/deterministic (see docs/STRATEGY_CATALOG.md) and must not
# reach into REAL. Capabilities here are *declared intent surface*, not permissions.


StrategyId = str


# 0.3.0: In Strategy Sandbox we allow strategies to emit only SIM proposals.
# No reads/writes, no REAL, no policy bypass. Inputs will be injected by SIM engine later.
SIM_STRATEGY_ALLOWED_ACTIONS_V030: FrozenSet[str] = frozenset({"SIM_OPEN", "SIM_CLOSE"})


def _is_valid_strategy_id(s: str) -> bool:
    # stable slug for replay & registry: lowercase ascii + digits + underscore
    return bool(re.fullmatch(r"[a-z0-9_]{3,64}", s or ""))


def _validate_capabilities(caps: FrozenSet[str]) -> None:
    # Must be known to Policy matrix (v2+) and must be within SIM strategy allowed surface.
    unknown = sorted([c for c in caps if c not in CAPABILITY_MATRIX_V2])
    if unknown:
        raise ValueError(f"Unknown capability in strategy declaration: {unknown}")

    bad = sorted([c for c in caps if c not in SIM_STRATEGY_ALLOWED_ACTIONS_V030])
    if bad:
        raise ValueError(f"Capability not allowed for SIM Strategy Sandbox v0.3.0: {bad}")


class Strategy(Protocol):
    def propose(self) -> List[SimProposal]: ...


@dataclass(frozen=True)
class StrategySpec:
    """
    Declarative strategy spec for Strategy Sandbox.

    - id: stable slug used by registry, replay, UI selection (later).
    - title: human readable name (UI).
    - capabilities: declared proposal action surface (NOT permissions).
    - factory: creates a Strategy instance (stateless by default in 0.3.0).
    """

    id: StrategyId
    title: str
    capabilities: FrozenSet[str]
    factory: Callable[[], Strategy]

    def validate(self) -> None:
        if not _is_valid_strategy_id(self.id):
            raise ValueError(f"Invalid strategy id: {self.id!r}")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Strategy title must be non-empty")
        if not isinstance(self.capabilities, frozenset):
            raise ValueError("Strategy capabilities must be frozenset[str]")
        _validate_capabilities(self.capabilities)
