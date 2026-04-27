import unittest

from contracts.state import CoreState, CORE_STATE_V1_DATA_KEYS


class TestCoreStateSchemaV1Freeze(unittest.TestCase):
    def test_core_state_v1_rejects_unknown_keys_on_construct(self):
        with self.assertRaises(ValueError):
            CoreState(schema_version=1, data={"boot_count": 0, "clock_mode": "SYSTEM", "NEW_FIELD": 1})

    def test_core_state_v1_from_dict_returns_none_on_unknown_keys(self):
        raw = {"schema_version": 1, "data": {"boot_count": 0, "clock_mode": "SYSTEM", "NEW_FIELD": 1}}
        self.assertIsNone(CoreState.from_dict(raw))

    def test_core_state_v1_canonical_keys_are_frozen(self):
        expected = {
            "boot_count",
            "clock_mode",
            "last_boot_mode",
            "last_boot_ts_utc",
            "last_runtime_root_hash",
            "last_sim_tick_kind",
            "last_sim_tick_ts_utc",
            "now_source",
            "obs_window_last_tick_kind",
            "obs_window_last_tick_ts_utc",
            "obs_window_opened_ts_utc",
            "obs_window_status",
            "obs_window_ticks_seen",
            "replay_hash",
            "sim_ticks_seen",
            "time_bucket_kind",
            "time_bucket_start_ts_utc",
            "time_bucket_ticks_seen",
        }
        self.assertEqual(set(CORE_STATE_V1_DATA_KEYS), expected)
