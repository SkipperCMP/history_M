from __future__ import annotations

import os
from contextlib import contextmanager


LOCK_DIR_NAME = "real_strategy_locks"


def _lock_dir(runtime_root: str) -> str:
    return os.path.join(str(runtime_root), LOCK_DIR_NAME)


def _lock_path(runtime_root: str, instance_id: str, purpose: str) -> str:
    return os.path.join(_lock_dir(runtime_root), f"{instance_id}__{purpose}.lock")


def acquire_instance_lock(*, runtime_root: str, instance_id: str, purpose: str) -> str:
    path = _lock_path(runtime_root, instance_id, purpose)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    fd = os.open(path, flags)
    try:
        os.write(fd, f"{instance_id}:{purpose}".encode("utf-8"))
    finally:
        os.close(fd)
    return path


def release_instance_lock(lock_path: str) -> None:
    if os.path.exists(lock_path):
        os.remove(lock_path)


@contextmanager
def instance_lock(*, runtime_root: str, instance_id: str, purpose: str):
    lock_path = acquire_instance_lock(
        runtime_root=str(runtime_root),
        instance_id=str(instance_id),
        purpose=str(purpose),
    )
    try:
        yield lock_path
    finally:
        release_instance_lock(lock_path)