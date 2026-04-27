from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional


StrategyHandler = Callable[..., Any]


class StrategyRegistry:
    def __init__(self) -> None:
        self._handlers: Dict[str, StrategyHandler] = {}

    def register(self, strategy_id: str, handler: StrategyHandler) -> None:
        sid = str(strategy_id or "").strip()
        if not sid:
            raise ValueError("strategy_id must be non-empty")
        if not callable(handler):
            raise TypeError("handler must be callable")
        self._handlers[sid] = handler

    def get(self, strategy_id: str) -> Optional[StrategyHandler]:
        return self._handlers.get(str(strategy_id or "").strip())

    def require(self, strategy_id: str) -> StrategyHandler:
        handler = self.get(strategy_id)
        if handler is None:
            raise KeyError(f"strategy handler not registered: {strategy_id!r}")
        return handler

    def list_ids(self) -> List[str]:
        return sorted(self._handlers.keys())


REAL_STRATEGY_REGISTRY = StrategyRegistry()