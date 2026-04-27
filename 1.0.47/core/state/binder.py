from __future__ import annotations
from datetime import datetime, timezone
from .ssot import SSOT
from contracts.snapshots import CoreSnapshot

def build_snapshot(ssot: SSOT) -> CoreSnapshot:
    ts = datetime.now(timezone.utc).isoformat()
    return CoreSnapshot(ts_utc=ts, status=dict(ssot.status))
