from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence, Set

from real.strategy_ranking import RankedStrategy
from real.strategy_runtime import StrategyInstanceState


@dataclass(frozen=True)
class StrategySelectionDecision:
    strategy_id: str
    decision: str
    reason_code: str
    rank: int | None = None
    score: float | None = None

    def to_dict(self) -> Dict[str, float | int | str | None]:
        return {
            "strategy_id": self.strategy_id,
            "decision": self.decision,
            "reason_code": self.reason_code,
            "rank": None if self.rank is None else int(self.rank),
            "score": None if self.score is None else float(round(self.score, 8)),
        }


def _active_strategy_ids(active_instances: Iterable[StrategyInstanceState]) -> Set[str]:
    out: Set[str] = set()
    for item in active_instances:
        sid = str(getattr(item, "strategy_id", "") or "").strip()
        if sid:
            out.add(sid)
    return out


def select_strategies(
    ranked: Sequence[RankedStrategy],
    *,
    active_instances: Sequence[StrategyInstanceState] | None = None,
    max_active_strategies: int = 1,
    top_n: int | None = None,
) -> List[StrategySelectionDecision]:
    active_instances = list(active_instances or [])
    active_ids = _active_strategy_ids(active_instances)
    active_count = len(active_ids)
    capacity = max(int(max_active_strategies) - active_count, 0)
    considered = list(ranked if top_n is None else ranked[: max(int(top_n), 0)])

    decisions: List[StrategySelectionDecision] = []
    for row in considered:
        sid = str(row.strategy_id or "")
        if sid in active_ids:
            decisions.append(
                StrategySelectionDecision(
                    strategy_id=sid,
                    decision="BLOCK",
                    reason_code="ALREADY_ACTIVE",
                    rank=row.rank,
                    score=row.score,
                )
            )
            continue
        if capacity <= 0:
            decisions.append(
                StrategySelectionDecision(
                    strategy_id=sid,
                    decision="BLOCK",
                    reason_code="ACTIVE_LIMIT_REACHED",
                    rank=row.rank,
                    score=row.score,
                )
            )
            continue
        decisions.append(
            StrategySelectionDecision(
                strategy_id=sid,
                decision="ALLOW",
                reason_code="TOP_RANKED_CAPACITY_AVAILABLE",
                rank=row.rank,
                score=row.score,
            )
        )
        capacity -= 1
    return decisions