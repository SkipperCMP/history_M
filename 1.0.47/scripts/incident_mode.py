from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


def write_incident(
    runtime_root: str,
    *,
    kind: str,
    status: str,
    run_ids: list[str],
    artifacts: dict[str, str],
    details: dict[str, Any],
) -> Path:
    """
    Incident package writer (SIM-only).

    Writes JSON report to:
      runtime_root/replays/incidents/incident_<kind>__<ids>__<ts>.json

    This is intentionally small and dependency-free.
    """
    rr = Path(runtime_root)
    incidents_dir = rr / "replays" / "incidents"
    incidents_dir.mkdir(parents=True, exist_ok=True)

    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    ids = "__".join([rid for rid in run_ids if isinstance(rid, str) and rid.strip()]) or "unknown"
    safe_kind = (kind or "unknown").strip().replace(" ", "_")
    name = f"incident_{safe_kind}__{ids}__{ts}.json"

    report = {
        "incident_kind": safe_kind,
        "status": status,
        "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "run_ids": list(run_ids),
        "artifacts": dict(artifacts),
        "details": dict(details),
    }

    path = incidents_dir / name
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path