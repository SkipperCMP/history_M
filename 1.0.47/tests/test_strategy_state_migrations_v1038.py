import unittest

from real.strategy_state_migrations import migrate_instance_state_payload


class TestStrategyStateMigrationsV1038(unittest.TestCase):
    def test_migration_adds_missing_optional_blocks(self):
        payload = migrate_instance_state_payload(
            {
                "instance_id": "inst-1",
                "strategy_id": "rocket_2_anchors",
                "state": "ENTERING",
            }
        )

        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["symbols"], {})
        self.assertEqual(payload["owned_assets"], [])
        self.assertEqual(payload["target_weights"], {})
        self.assertEqual(payload["allocated_qty"], {})
        self.assertEqual(payload["owned_orders"], [])
        self.assertEqual(payload["protective_orders"], [])
        self.assertIsNone(payload["recovery"])
        self.assertIsNone(payload["ownership"])

    def test_future_schema_is_rejected(self):
        with self.assertRaises(RuntimeError):
            migrate_instance_state_payload(
                {
                    "instance_id": "inst-1",
                    "strategy_id": "rocket_2_anchors",
                    "state": "ENTERING",
                    "schema_version": 999,
                }
            )