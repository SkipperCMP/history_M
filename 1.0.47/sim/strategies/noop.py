from __future__ import annotations

from dataclasses import dataclass
from typing import List

from contracts.sim import SimProposal


@dataclass(frozen=True)
class NoopStrategy:
    """Reference strategy for Strategy Sandbox (SIM).

    Emits no proposals. Useful for wiring registry + UI without changing SIM behavior.
    """

    def propose(self) -> List[SimProposal]:
        return []
