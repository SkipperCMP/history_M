from __future__ import annotations

from typing import Iterable, Optional, Protocol

from contracts.events import Event
from contracts.state import CoreState
from contracts.snapshots import CoreSnapshot


class Storage(Protocol):
    """
    Storage is an abstract interface for all runtime artifacts.

    Core is allowed to depend ONLY on this contract,
    never on filesystem / runtime paths / concrete implementations.
    """

    def read_snapshot(self) -> Optional[CoreSnapshot]:
        """Read last known core snapshot, if any."""

    def write_snapshot(self, snapshot: CoreSnapshot) -> None:
        """Persist last known core snapshot (artifact)."""

    def append_event(self, event: Event) -> None:
        """Persist a single event (append-only)."""

    def iter_events(self, limit: int = 200) -> Iterable[Event]:
        """Iterate recent events for diagnostics / replay."""

    def probe_state(self) -> str:
        """Return diagnostic status for state.json: OK/MISSING/CORRUPT."""
        raise NotImplementedError

    # --- 0.1.x: Core State (SSOT) ---
    def read_state(self) -> Optional[CoreState]:
        """Read persisted core state (SSOT), if any."""
        raise NotImplementedError

    def write_state(self, state: CoreState) -> None:
        """Persist core state (SSOT)."""
        raise NotImplementedError
