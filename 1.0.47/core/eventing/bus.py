from __future__ import annotations
from typing import List
from contracts.events import Event

class InMemoryEventBus:
    def __init__(self) -> None:
        self._events: List[Event] = []

    def publish(self, ev: Event) -> None:
        self._events.append(ev)

    def last(self, n: int = 200) -> List[Event]:
        return self._events[-n:]
