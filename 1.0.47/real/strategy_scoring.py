from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Iterable, List

from real.strategy_outcomes import StrategyOutcomeRecord


@dataclass(frozen=True)
class StrategyScore:
    strategy_id: str
    outcomes_count: int
    wins_count: int
    losses_count: int
    win_rate: float
    avg_pnl: float
    total_pnl: float
    max_drawdown: float
    risk_adjusted_return: float
    score: float

    def to_dict(self) -> Dict[str, float | int | str]:
        return {
            "strategy_id": self.strategy_id,
            "outcomes_count": int(self.outcomes_count),
            "wins_count": int(self.wins_count),
            "losses_count": int(self.losses_count),
            "win_rate": float(round(self.win_rate, 8)),
            "avg_pnl": float(round(self.avg_pnl, 8)),
            "total_pnl": float(round(self.total_pnl, 8)),
            "max_drawdown": float(round(self.max_drawdown, 8)),
            "risk_adjusted_return": float(round(self.risk_adjusted_return, 8)),
            "score": float(round(self.score, 8)),
        }


def _safe_div(num: float, den: float) -> float:
    if den == 0:
        return 0.0
    return float(num) / float(den)


def _risk_adjusted_return(pnls: List[float]) -> float:
    if not pnls:
        return 0.0
    mean = sum(pnls) / len(pnls)
    if len(pnls) == 1:
        return mean
    variance = sum((x - mean) ** 2 for x in pnls) / len(pnls)
    std = math.sqrt(max(variance, 0.0))
    if std == 0.0:
        return mean
    return mean / std


def _max_drawdown(pnls: List[float]) -> float:
    equity = 0.0
    peak = 0.0
    drawdown = 0.0
    for pnl in pnls:
        equity += float(pnl)
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return drawdown


def score_strategy_outcomes(strategy_id: str, outcomes: Iterable[StrategyOutcomeRecord]) -> StrategyScore:
    rows = [x for x in outcomes if str(x.strategy_id) == str(strategy_id)]
    rows.sort(key=lambda x: (str(x.closed_at_utc or ""), str(x.instance_id or "")))
    pnls = [float(x.pnl_quote) for x in rows]
    outcomes_count = len(rows)
    wins_count = sum(1 for x in rows if bool(x.success))
    losses_count = max(outcomes_count - wins_count, 0)
    win_rate = _safe_div(wins_count, outcomes_count)
    total_pnl = sum(pnls)
    avg_pnl = _safe_div(total_pnl, outcomes_count)
    max_drawdown = _max_drawdown(pnls)
    risk_adjusted_return = _risk_adjusted_return(pnls)
    score = (
        (win_rate * 100.0)
        + (avg_pnl * 10.0)
        + (risk_adjusted_return * 5.0)
        - (max_drawdown * 2.0)
        + float(outcomes_count)
    )
    return StrategyScore(
        strategy_id=str(strategy_id or ""),
        outcomes_count=outcomes_count,
        wins_count=wins_count,
        losses_count=losses_count,
        win_rate=win_rate,
        avg_pnl=avg_pnl,
        total_pnl=total_pnl,
        max_drawdown=max_drawdown,
        risk_adjusted_return=risk_adjusted_return,
        score=score,
    )


def score_all_strategies(outcomes: Iterable[StrategyOutcomeRecord]) -> Dict[str, StrategyScore]:
    groups: Dict[str, List[StrategyOutcomeRecord]] = {}
    for item in outcomes:
        sid = str(item.strategy_id or "").strip()
        if not sid:
            continue
        groups.setdefault(sid, []).append(item)
    return {sid: score_strategy_outcomes(sid, rows) for sid, rows in sorted(groups.items())}