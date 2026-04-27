from __future__ import annotations
from typing import Protocol, Dict, Any, List


class ExchangeAdapter(Protocol):
    """
    0.6.0: Exchange adapter contract (skeleton).

    Invariants:
    - No network calls are performed by default in skeleton builds.
    - Concrete adapters may raise if invoked without explicit operator arming.
    """

    def get_exchange_info(self) -> Dict[str, Any]: ...
    def get_balances(self) -> List[Dict[str, Any]]: ...
    def place_order(self, payload: Dict[str, Any]) -> Dict[str, Any]: ...
