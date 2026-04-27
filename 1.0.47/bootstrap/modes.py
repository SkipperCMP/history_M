from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

Mode = Literal["ui", "headless", "sim-only", "real-only"]

@dataclass(frozen=True)
class LaunchConfig:
    mode: Mode = "ui"
