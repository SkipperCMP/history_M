from __future__ import annotations

from pathlib import Path

from contracts.runtime import RuntimePaths
from core.clock.system_clock import SystemClock
from core.services import CoreServices
from infra.storage.file_runtime_io import FileRuntimeIO


def _load_local_env_file(env_path: str = ".env") -> None:
    """
    Load local .env key=value pairs into os.environ without overriding explicit env vars.

    Contract:
    - local operator convenience only
    - untracked/local file expected
    - explicit process env has priority
    - invalid lines are ignored fail-closed
    """
    p = Path(env_path)
    if not p.exists() or not p.is_file():
        return

    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except Exception:
        return

    import os

    for raw in lines:
        line = str(raw).strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = str(key).strip()
        if not key:
            continue

        value = str(value).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"\"", "'"}:
            value = value[1:-1]

        os.environ.setdefault(key, value)


def build_core_services(runtime_root: str) -> CoreServices:
    """
    Build concrete services and return CoreServices.

    This is the ONLY place where concrete infra implementations are created.
    """
    paths = RuntimePaths(root=runtime_root)
    storage = FileRuntimeIO(paths)
    clock = SystemClock()
    return CoreServices(clock=clock, storage=storage)