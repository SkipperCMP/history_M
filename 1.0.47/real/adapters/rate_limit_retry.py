from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Tuple, Type, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class RateLimitState:
    """
    Deterministic interval rate limiter.
    - rate_per_sec: allowed operations per second
    - next_allowed_ts: next time (seconds, monotonic-like) when operation is allowed
    """
    rate_per_sec: float
    next_allowed_ts: float = 0.0

    def acquire(self, now_ts: float) -> Tuple["RateLimitState", float]:
        """
        Returns (new_state, wait_seconds). Does NOT sleep.
        """
        if self.rate_per_sec <= 0:
            # Fully blocked; deterministic "infinite" wait
            return self, float("inf")

        min_interval = 1.0 / self.rate_per_sec
        allowed_ts = max(self.next_allowed_ts, now_ts)

        wait = max(0.0, allowed_ts - now_ts)
        new_next = allowed_ts + min_interval
        return RateLimitState(rate_per_sec=self.rate_per_sec, next_allowed_ts=new_next), wait


@dataclass(frozen=True)
class RetryPolicy:
    """
    Deterministic exponential backoff retry policy (no jitter).
    """
    max_attempts: int = 3
    base_delay_sec: float = 0.25
    max_delay_sec: float = 5.0

    def delay_for_attempt(self, attempt_index: int) -> float:
        """
        attempt_index: 1-based (1..max_attempts-1) representing delay before next attempt.
        """
        if attempt_index <= 0:
            return 0.0
        d = self.base_delay_sec * (2 ** (attempt_index - 1))
        return min(d, self.max_delay_sec)


def call_with_rate_limit_and_retry(
    fn: Callable[[], T],
    *,
    rate_limit: Optional[RateLimitState] = None,
    retry: Optional[RetryPolicy] = None,
    retry_on: Tuple[Type[BaseException], ...] = (RuntimeError,),
    now: Optional[Callable[[], float]] = None,
    sleep: Optional[Callable[[float], None]] = None,
) -> Tuple[T, Optional[RateLimitState]]:
    """
    Deterministic wrapper:
    - optional rate limiting (stateful; returns updated state)
    - optional retries with exponential backoff (no jitter)

    NOTE: This function is safe to test without real sleeping by injecting `sleep`.
    """
    rl_state = rate_limit
    rp = retry or RetryPolicy()
    _now = now or (lambda: 0.0)

    # Rate-limit before FIRST attempt
    if rl_state is not None:
        rl_state, wait = rl_state.acquire(_now())
        if sleep is not None and wait > 0:
            sleep(wait)

    last_exc: Optional[BaseException] = None

    attempts = max(1, int(rp.max_attempts))
    for attempt in range(1, attempts + 1):
        try:
            return fn(), rl_state
        except retry_on as e:
            last_exc = e
            if attempt >= attempts:
                break
            delay = rp.delay_for_attempt(attempt)
            if sleep is not None and delay > 0:
                sleep(delay)
            continue

    assert last_exc is not None
    raise last_exc