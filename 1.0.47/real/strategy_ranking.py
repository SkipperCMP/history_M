from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List

from real.strategy_scoring import StrategyScore


@dataclass(frozen=True)
class RankedStrategy:
    rank: int
    strategy_id: str
    score: float
    outcomes_count: int
    win_rate: float
    avg_pnl: float
    max_drawdown: float
    risk_adjusted_return: float

    def to_dict(self) -> Dict[str, float | int | str]:
        return {
            "rank": int(self.rank),
            "strategy_id": self.strategy_id,
            "score": float(round(self.score, 8)),
            "outcomes_count": int(self.outcomes_count),
            "win_rate": float(round(self.win_rate, 8)),
            "avg_pnl": float(round(self.avg_pnl, 8)),
            "max_drawdown": float(round(self.max_drawdown, 8)),
            "risk_adjusted_return": float(round(self.risk_adjusted_return, 8)),
        }


def rank_strategies(scores: Dict[str, StrategyScore] | Iterable[StrategyScore], *, top_n: int | None = None) -> List[RankedStrategy]:
    if isinstance(scores, dict):
        rows = list(scores.values())
    else:
        rows = list(scores)
    rows.sort(
        key=lambda x: (
            -float(x.score),
            -float(x.avg_pnl),
            -float(x.win_rate),
            float(x.max_drawdown),
            str(x.strategy_id),
        )
    )
    ranked: List[RankedStrategy] = []
    for idx, row in enumerate(rows, start=1):
        ranked.append(
            RankedStrategy(
                rank=idx,
                strategy_id=str(row.strategy_id),
                score=float(row.score),
                outcomes_count=int(row.outcomes_count),
                win_rate=float(row.win_rate),
                avg_pnl=float(row.avg_pnl),
                max_drawdown=float(row.max_drawdown),
                risk_adjusted_return=float(row.risk_adjusted_return),
            )
        )
    if top_n is None:
        return ranked
    return ranked[: max(int(top_n), 0)]