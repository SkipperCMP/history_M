from __future__ import annotations
from contracts.snapshots import CoreSnapshot
from core.health import StatusService

class SnapshotService:
    def __init__(self, status_service: StatusService) -> None:
        self._status = status_service

    def get(self) -> CoreSnapshot:
        return self._status.snapshot()
