import unittest

from sim.engine import run_strategy_sandbox


class TestSimStrategyThresholdPriceV036(unittest.TestCase):
    def test_noop_when_price_missing(self):
        evs = run_strategy_sandbox(
            now_utc="2026-02-18T00:00:00+00:00",
            strategy_id="threshold_price",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 1,
                "ts_observed_utc": "2026-02-18T00:00:00+00:00",
            },
        )
        self.assertEqual(evs, [])

    def test_emits_open_when_price_ge_threshold(self):
        evs = run_strategy_sandbox(
            now_utc="2026-02-18T00:00:00+00:00",
            strategy_id="threshold_price",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 1,
                "ts_observed_utc": "2026-02-18T00:00:00+00:00",
                "symbol": "BTCUSDT",
                "price": 100.0,
            },
        )
        self.assertEqual(len(evs), 1)
        self.assertEqual((evs[0].payload or {}).get("action"), "SIM_OPEN")

    def test_emits_close_when_price_lt_threshold(self):
        # We don't configure threshold via code in this stage; default threshold=0.0 -> price<0 closes.
        evs = run_strategy_sandbox(
            now_utc="2026-02-18T00:00:00+00:00",
            strategy_id="threshold_price",
            sim_observation={
                "payload_version": 2,
                "snapshot_state": "OK",
                "events_seen": 1,
                "ts_observed_utc": "2026-02-18T00:00:00+00:00",
                "symbol": "BTCUSDT",
                "price": -1.0,
            },
        )
        self.assertEqual(len(evs), 1)
        self.assertEqual((evs[0].payload or {}).get("action"), "SIM_CLOSE")
