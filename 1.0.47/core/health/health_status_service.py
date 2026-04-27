from __future__ import annotations
from contracts.snapshots import CoreSnapshot
from core.state.ssot import SSOT
from core.state.binder import build_snapshot

class StatusService:
    def __init__(self, ssot: SSOT) -> None:
        self._ssot = ssot

    def snapshot(self) -> CoreSnapshot:
        return build_snapshot(self._ssot)
