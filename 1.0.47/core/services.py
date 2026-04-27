from __future__ import annotations

from dataclasses import dataclass

from contracts.clock import Clock
from contracts.storage import Storage


@dataclass(frozen=True)
class CoreServices:
    """
    Core dependency container.

    Rule:
    - Core code must depend on abstractions (contracts/*),
      not on concrete implementations (infra/*).
    """
    clock: Clock
    storage: Storage
