import unittest

from real.adapters.rate_limit_retry import RateLimitState, RetryPolicy, call_with_rate_limit_and_retry


class TestRealRateLimitRetryV0511(unittest.TestCase):
    def test_retry_policy_exponential_backoff_capped(self):
        rp = RetryPolicy(max_attempts=5, base_delay_sec=0.25, max_delay_sec=0.7)
        # delays before attempts 2..5 correspond to attempt_index 1..4
        self.assertAlmostEqual(rp.delay_for_attempt(1), 0.25)
        self.assertAlmostEqual(rp.delay_for_attempt(2), 0.5)
        self.assertAlmostEqual(rp.delay_for_attempt(3), 0.7)  # capped
        self.assertAlmostEqual(rp.delay_for_attempt(4), 0.7)  # capped

    def test_call_with_retry_sleeps_expected_delays(self):
        calls = {"n": 0}
        slept = []

        def fn():
            calls["n"] += 1
            if calls["n"] < 3:
                raise RuntimeError("transient")
            return 42

        def fake_sleep(sec: float):
            slept.append(sec)

        rp = RetryPolicy(max_attempts=5, base_delay_sec=0.1, max_delay_sec=1.0)
        value, _ = call_with_rate_limit_and_retry(
            fn,
            retry=rp,
            sleep=fake_sleep,
        )
        self.assertEqual(value, 42)
        # two failures => two sleeps: 0.1 then 0.2
        self.assertEqual(slept, [0.1, 0.2])

    def test_rate_limiter_intervals(self):
        # rate 2/sec => interval 0.5 sec
        rl = RateLimitState(rate_per_sec=2.0, next_allowed_ts=0.0)

        rl, w1 = rl.acquire(10.0)
        self.assertAlmostEqual(w1, 0.0)

        rl, w2 = rl.acquire(10.0)
        self.assertAlmostEqual(w2, 0.5)

        rl, w3 = rl.acquire(10.25)
        # next allowed was 11.0; now 10.25 => wait 0.75
        self.assertAlmostEqual(w3, 0.75)

    def test_rate_limit_then_retry_order(self):
        # verify rate-limit sleep happens before first attempt, then retry sleeps.
        slept = []
        now_ts = {"v": 100.0}
        calls = {"n": 0}

        def fake_now():
            return now_ts["v"]

        def fake_sleep(sec: float):
            slept.append(sec)

        def fn():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("fail once")
            return "ok"

        rl = RateLimitState(rate_per_sec=1.0, next_allowed_ts=100.5)  # wait 0.5
        rp = RetryPolicy(max_attempts=3, base_delay_sec=0.2, max_delay_sec=1.0)

        v, _ = call_with_rate_limit_and_retry(
            fn,
            rate_limit=rl,
            retry=rp,
            now=fake_now,
            sleep=fake_sleep,
        )
        self.assertEqual(v, "ok")
        # first: rate-limit wait 0.5; then: retry delay 0.2
        self.assertEqual(slept, [0.5, 0.2])