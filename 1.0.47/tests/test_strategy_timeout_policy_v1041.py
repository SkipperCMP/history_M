import unittest

from real.strategy_timeout_policy import (
    seconds_between_utc,
    snapshot_age_sec,
    snapshot_freshness_status,
)


class TestStrategyTimeoutPolicyV1041(unittest.TestCase):
    def test_seconds_between_utc_is_deterministic(self):
        age = seconds_between_utc("2026-03-28T10:00:00Z", "2026-03-28T10:05:30Z")
        self.assertEqual(age, 330.0)

    def test_snapshot_freshness_marks_old_payload_stale(self):
        freshness = snapshot_freshness_status(
            "2000-01-01T00:00:00Z",
            now_utc="2026-03-28T10:00:00Z",
        )
        self.assertEqual(freshness, "STALE")

    def test_snapshot_age_sec_works_with_explicit_now(self):
        age = snapshot_age_sec(
            "2026-03-28T10:00:00Z",
            now_utc="2026-03-28T10:03:00Z",
        )
        self.assertEqual(age, 180.0)