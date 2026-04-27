from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol, Iterable, Optional
from .events import Event
from .snapshots import CoreSnapshot

@dataclass(frozen=True)
class RuntimePaths:
    root: str
