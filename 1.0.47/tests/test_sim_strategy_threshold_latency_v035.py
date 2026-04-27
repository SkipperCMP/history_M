import unittest

from sim.engine import run_strategy_sandbox


class TestSimStrategyThresholdLatencyV035(unittest.TestCase):
    def test_noop_without_latency_ms(self):
        evs = run_strategy_sandbox(
            now_utc="2026-02-17T00:00:00+00:00",
            strategy_id="threshold_latency",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 10,
                "ts_observed_utc": "2026-02-17T00:00:00+00:00",
            },
        )
        self.assertEqual(evs, [])

    def test_emits_open_when_latency_ge_threshold(self):
        evs = run_strategy_sandbox(
            now_utc="2026-02-17T00:00:00+00:00",
            strategy_id="threshold_latency",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 10,
                "ts_observed_utc": "2026-02-17T00:00:00+00:00",
                "latency_ms": 1500,
            },
        )
        self.assertEqual(len(evs), 1)
        self.assertEqual((evs[0].payload or {}).get("action"), "SIM_OPEN")

    def test_emits_close_when_latency_lt_threshold(self):
        evs = run_strategy_sandbox(
            now_utc="2026-02-17T00:00:00+00:00",
            strategy_id="threshold_latency",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 10,
                "ts_observed_utc": "2026-02-17T00:00:00+00:00",
                "latency_ms": 10,
            },
        )
        self.assertEqual(len(evs), 1)
        self.assertEqual((evs[0].payload or {}).get("action"), "SIM_CLOSE")
