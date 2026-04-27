import tempfile
import unittest

from real.strategy_runtime import StrategyInstanceState
from real.strategy_state_store import (
    delete_instance_state,
    list_archived_instance_ids,
    list_archived_instance_states,
    list_instance_ids,
    load_archived_instance_state,
    load_instance_state,
    save_instance_state,
)


class TestStrategyStateStoreArchiveV1042(unittest.TestCase):
    def test_terminal_state_moves_instance_to_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            active = StrategyInstanceState(
                instance_id="inst-1",
                strategy_id="rocket_2_anchors",
                state="ACTIVE",
                symbols={"rocket": "ETHUSDT"},
                last_updated_utc="2026-03-29T10:00:00Z",
            )
            save_instance_state(tmp, active)

            self.assertEqual(list_instance_ids(tmp), ["inst-1"])
            self.assertEqual(list_archived_instance_ids(tmp), [])
            self.assertIsNotNone(load_instance_state(tmp, "inst-1"))
            self.assertIsNone(load_archived_instance_state(tmp, "inst-1"))

            closed = StrategyInstanceState(
                instance_id="inst-1",
                strategy_id="rocket_2_anchors",
                state="CLOSED",
                symbols={"rocket": "ETHUSDT"},
                last_updated_utc="2026-03-29T10:05:00Z",
            )
            save_instance_state(tmp, closed)

            self.assertEqual(list_instance_ids(tmp), [])
            self.assertEqual(list_archived_instance_ids(tmp), ["inst-1"])
            self.assertIsNone(load_instance_state(tmp, "inst-1"))
            self.assertIsNotNone(load_archived_instance_state(tmp, "inst-1"))
            self.assertEqual(load_archived_instance_state(tmp, "inst-1").state, "CLOSED")

    def test_delete_instance_state_removes_active_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            closed = StrategyInstanceState(
                instance_id="inst-2",
                strategy_id="rocket_2_anchors",
                state="ERROR_HALT",
                symbols={"rocket": "ETHUSDT"},
                last_updated_utc="2026-03-29T11:00:00Z",
            )
            save_instance_state(tmp, closed)

            self.assertEqual(list_archived_instance_ids(tmp), ["inst-2"])
            self.assertEqual(len(list_archived_instance_states(tmp)), 1)

            delete_instance_state(tmp, "inst-2")

            self.assertEqual(list_instance_ids(tmp), [])
            self.assertEqual(list_archived_instance_ids(tmp), [])
            self.assertIsNone(load_instance_state(tmp, "inst-2"))
            self.assertIsNone(load_archived_instance_state(tmp, "inst-2"))