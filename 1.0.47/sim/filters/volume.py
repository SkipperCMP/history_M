from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VolumeFilter:
    """
    Simple deterministic volume threshold filter (SIM-only).
    Passes if volume >= min_volume.
    """

    min_volume: float

    def allow(self, volume: float) -> bool:
        return float(volume) >= float(self.min_volume)