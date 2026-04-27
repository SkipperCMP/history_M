from __future__ import annotations

import json
from contracts.state import CoreState, StateArtifactStatus, migrate_state_dict
from pathlib import Path
from typing import Iterable, Optional

from contracts.events import Event
from contracts.runtime import RuntimePaths
from contracts.storage import Storage
from contracts.snapshots import CoreSnapshot, migrate_snapshot_dict, SNAPSHOT_SCHEMA_VERSION_V1


class FileRuntimeIO(Storage):
    """Filesystem-backed RuntimeIO.

    Runtime directory is an *artifact store* (excluded from git/zip),
    but implementations live in infra.
    """

    def __init__(self, paths: RuntimePaths) -> None:
        self._root = Path(paths.root)
        self._status_path = self._root / "status.json"
        self._state_path = self._root / "state.json"
        self._events_path = self._root / "events.jsonl"

        # Diagnostics for "written but rejected on read" situations.
        self.last_iter_rejected_count: int = 0
        self.last_iter_last_reject_reason: Optional[str] = None

        # Snapshot read diagnostics (0.4.13): distinguish "future schema" from other failures.
        self.last_snapshot_reject_reason: Optional[str] = None
        self.last_snapshot_observed_schema_version: Optional[int] = None

        # State read diagnostics (0.9.1): make compatibility failures explainable.
        self.last_state_reject_reason: Optional[str] = None
        self.last_state_observed_schema_version: Optional[int] = None

    def _ensure_root(self) -> None:
        self._root.mkdir(parents=True, exist_ok=True)

    def read_snapshot(self) -> Optional[CoreSnapshot]:
        if not self._status_path.exists():
            # Reset diagnostics for this read.
            self.last_snapshot_reject_reason = None
            self.last_snapshot_observed_schema_version = None
            return None

        # Reset diagnostics for this read.
        self.last_snapshot_reject_reason = None
        self.last_snapshot_observed_schema_version = None

        try:
            data = json.loads(self._status_path.read_text(encoding="utf-8"))
        except Exception:
            # If runtime artifact is corrupted, caller can degrade.
            self.last_snapshot_reject_reason = "CORRUPT_JSON"
            return None

        if not isinstance(data, dict):
            self.last_snapshot_reject_reason = "BAD_FORMAT"
            return None

        raw_v = data.get("schema_version", 0)
        try:
            v_int = int(raw_v)
        except Exception:
            self.last_snapshot_reject_reason = "BAD_SCHEMA_VERSION"
            return None

        self.last_snapshot_observed_schema_version = int(v_int)

        # 0.4.13: future schema is a hard incompatibility (must be explainable).
        if v_int > SNAPSHOT_SCHEMA_VERSION_V1:
            self.last_snapshot_reject_reason = "FUTURE_SCHEMA"
            return None

        migrated = migrate_snapshot_dict(data)
        if migrated is None:
            # Missing migration path or other incompatibility.
            self.last_snapshot_reject_reason = "INCOMPATIBLE"
            return None

        snap = CoreSnapshot.from_dict(migrated)
        if snap is None:
            self.last_snapshot_reject_reason = "INCOMPATIBLE"
            return None
        return snap

    def write_snapshot(self, snap: CoreSnapshot) -> None:
        self._ensure_root()
        text = json.dumps(snap.to_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"

        tmp_path = self._status_path.with_name(self._status_path.name + ".tmp")
        tmp_path.write_text(text, encoding="utf-8")
        tmp_path.replace(self._status_path)

    # --- 0.1.x: Core State (state.json) ---
    def _reset_state_diagnostics(self) -> None:
        self.last_state_reject_reason = None
        self.last_state_observed_schema_version = None

    def _load_state_artifact(self) -> tuple[Optional[dict], str]:
        if not self._state_path.exists():
            self._reset_state_diagnostics()
            return None, StateArtifactStatus.MISSING

        self._reset_state_diagnostics()

        try:
            data = json.loads(self._state_path.read_text(encoding="utf-8"))
        except Exception:
            self.last_state_reject_reason = "CORRUPT_JSON"
            return None, StateArtifactStatus.CORRUPT

        if not isinstance(data, dict):
            self.last_state_reject_reason = "BAD_FORMAT"
            return None, StateArtifactStatus.CORRUPT

        raw_v = data.get("schema_version", 1)
        try:
            v_int = int(raw_v)
        except Exception:
            self.last_state_reject_reason = "BAD_SCHEMA_VERSION"
            return None, StateArtifactStatus.CORRUPT

        self.last_state_observed_schema_version = int(v_int)

        if v_int > 1:
            self.last_state_reject_reason = "FUTURE_SCHEMA"
            return None, StateArtifactStatus.INCOMPATIBLE

        migrated = migrate_state_dict(data)
        if migrated is None:
            self.last_state_reject_reason = "INCOMPATIBLE"
            return None, StateArtifactStatus.INCOMPATIBLE

        return migrated, StateArtifactStatus.OK

    def probe_state(self) -> str:
        migrated, status = self._load_state_artifact()
        if status != StateArtifactStatus.OK:
            return status
        st = CoreState.from_dict(migrated) if migrated is not None else None
        if st is None:
            self.last_state_reject_reason = "INCOMPATIBLE"
            return StateArtifactStatus.INCOMPATIBLE
        return StateArtifactStatus.OK

    def read_state(self) -> Optional[CoreState]:
        migrated, status = self._load_state_artifact()
        if status != StateArtifactStatus.OK or migrated is None:
            return None
        st = CoreState.from_dict(migrated)
        if st is None:
            self.last_state_reject_reason = "INCOMPATIBLE"
            self.last_state_observed_schema_version = int(migrated.get("schema_version", 1))
            return None
        return st

    def write_state(self, state: CoreState) -> None:
        self._ensure_root()
        text = json.dumps(state.to_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"

        tmp_path = self._state_path.with_name(self._state_path.name + ".tmp")
        tmp_path.write_text(text, encoding="utf-8")
        tmp_path.replace(self._state_path)

    def append_event(self, ev: Event) -> None:
        self._ensure_root()
        line = json.dumps(ev.to_dict(), ensure_ascii=False)
        with self._events_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def iter_events(self, limit: int = 200) -> Iterable[Event]:
        if not self._events_path.exists():
            return []

        # Reset diagnostics for this read.
        self.last_iter_rejected_count = 0
        self.last_iter_last_reject_reason = None

        # Read last N lines without loading huge files into memory.
        lines = self._tail_lines(self._events_path, max_lines=max(1, limit))
        out: list[Event] = []
        for ln in lines:
            ln = ln.strip()
            if not ln:
                continue
            try:
                d = json.loads(ln)
            except Exception:
                self.last_iter_rejected_count += 1
                self.last_iter_last_reject_reason = "BAD_JSON"
                continue

            ev = Event.from_dict(d)
            if ev is None:
                self.last_iter_rejected_count += 1
                self.last_iter_last_reject_reason = Event.rejection_reason(d) or "REJECTED"
                continue
            out.append(ev)
        return out

    @staticmethod
    def _tail_lines(path: Path, max_lines: int) -> list[str]:
        # Simple tail implementation (sufficient for small project skeleton).
        # If file is large, this still avoids reading it fully by chunking.
        chunk_size = 8192
        data = b""
        with path.open("rb") as f:
            f.seek(0, 2)
            end = f.tell()
            pos = end
            while pos > 0 and data.count(b"\n") <= max_lines:
                read_size = chunk_size if pos >= chunk_size else pos
                pos -= read_size
                f.seek(pos)
                data = f.read(read_size) + data
        text = data.decode("utf-8", errors="replace")
        return text.splitlines()[-max_lines:]
