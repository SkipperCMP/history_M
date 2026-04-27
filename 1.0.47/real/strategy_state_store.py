from __future__ import annotations

import json
import os
from typing import List, Optional

from real.strategy_runtime import StrategyInstanceState
from real.strategy_state_migrations import migrate_instance_state_payload
from real.strategy_terminal_states import is_terminal_strategy_state


STATE_DIR_NAME = "real_strategy_state"
ARCHIVE_STATE_DIR_NAME = "real_strategy_state_archive"
INDEX_FILENAME = "index.json"


def _state_dir(runtime_root: str) -> str:
    return os.path.join(str(runtime_root), STATE_DIR_NAME)


def _archive_state_dir(runtime_root: str) -> str:
    return os.path.join(str(runtime_root), ARCHIVE_STATE_DIR_NAME)


def _index_path(runtime_root: str) -> str:
    return os.path.join(_state_dir(runtime_root), INDEX_FILENAME)


def _archive_index_path(runtime_root: str) -> str:
    return os.path.join(_archive_state_dir(runtime_root), INDEX_FILENAME)


def _state_path(runtime_root: str, instance_id: str) -> str:
    return os.path.join(_state_dir(runtime_root), f"state_{instance_id}.json")


def _archive_state_path(runtime_root: str, instance_id: str) -> str:
    return os.path.join(_archive_state_dir(runtime_root), f"state_{instance_id}.json")


def _atomic_write_json(path: str, payload: object) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp_path, path)


def _delete_file_if_exists(path: str) -> None:
    if os.path.exists(path):
        os.remove(path)


def _list_ids_from_index(path: str) -> List[str]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if not isinstance(payload, dict):
        return []
    items = payload.get("instance_ids")
    if not isinstance(items, list):
        return []
    out: List[str] = []
    for item in items:
        s = str(item or "").strip()
        if s:
            out.append(s)
    return sorted(set(out))


def list_instance_ids(runtime_root: str) -> List[str]:
    return _list_ids_from_index(_index_path(runtime_root))


def list_archived_instance_ids(runtime_root: str) -> List[str]:
    return _list_ids_from_index(_archive_index_path(runtime_root))


def _write_index(path: str, instance_ids: List[str]) -> None:
    _atomic_write_json(
        path,
        {
            "schema_version": 1,
            "instance_ids": sorted(set(str(x) for x in instance_ids if str(x).strip())),
        },
    )


def _load_state_from_path(path: str) -> Optional[StrategyInstanceState]:
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if not isinstance(payload, dict):
        return None
    migrated = migrate_instance_state_payload(payload)
    return StrategyInstanceState.from_dict(migrated)


def save_instance_state(runtime_root: str, state: StrategyInstanceState) -> None:
    instance_id = str(state.instance_id)

    active_ids = list_instance_ids(runtime_root)
    archived_ids = list_archived_instance_ids(runtime_root)

    if is_terminal_strategy_state(state.state):
        _atomic_write_json(_archive_state_path(runtime_root, instance_id), state.to_dict())
        _delete_file_if_exists(_state_path(runtime_root, instance_id))

        active_ids = [x for x in active_ids if x != instance_id]
        if instance_id not in archived_ids:
            archived_ids.append(instance_id)

        _write_index(_index_path(runtime_root), active_ids)
        _write_index(_archive_index_path(runtime_root), archived_ids)
        return

    _atomic_write_json(_state_path(runtime_root, instance_id), state.to_dict())
    _delete_file_if_exists(_archive_state_path(runtime_root, instance_id))

    archived_ids = [x for x in archived_ids if x != instance_id]
    if instance_id not in active_ids:
        active_ids.append(instance_id)

    _write_index(_index_path(runtime_root), active_ids)
    _write_index(_archive_index_path(runtime_root), archived_ids)


def load_instance_state(runtime_root: str, instance_id: str) -> Optional[StrategyInstanceState]:
    return _load_state_from_path(_state_path(runtime_root, instance_id))


def load_archived_instance_state(runtime_root: str, instance_id: str) -> Optional[StrategyInstanceState]:
    return _load_state_from_path(_archive_state_path(runtime_root, instance_id))


def list_instance_states(runtime_root: str) -> List[StrategyInstanceState]:
    out: List[StrategyInstanceState] = []
    for instance_id in list_instance_ids(runtime_root):
        item = load_instance_state(runtime_root, instance_id)
        if item is not None:
            out.append(item)
    return out


def list_archived_instance_states(runtime_root: str) -> List[StrategyInstanceState]:
    out: List[StrategyInstanceState] = []
    for instance_id in list_archived_instance_ids(runtime_root):
        item = load_archived_instance_state(runtime_root, instance_id)
        if item is not None:
            out.append(item)
    return out


def delete_instance_state(runtime_root: str, instance_id: str) -> None:
    _delete_file_if_exists(_state_path(runtime_root, instance_id))
    _delete_file_if_exists(_archive_state_path(runtime_root, instance_id))

    active_ids = [x for x in list_instance_ids(runtime_root) if x != instance_id]
    archived_ids = [x for x in list_archived_instance_ids(runtime_root) if x != instance_id]

    _write_index(_index_path(runtime_root), active_ids)
    _write_index(_archive_index_path(runtime_root), archived_ids)