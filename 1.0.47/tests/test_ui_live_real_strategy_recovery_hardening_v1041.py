import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveRealStrategyRecoveryHardeningV1041(unittest.TestCase):
    def test_dashboard_renders_recovery_hardening_fields(self):
        status = {
            "real_strategy_protection": {
                "version": 1,
                "status": "ATTENTION",
                "items_count": 1,
                "summary": "Protection attention required.",
                "items": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "instance_id": "inst-1",
                        "state": "ACTIVE",
                        "protection_status": "TRIGGERED_OFFLINE",
                        "protective_orders_count": 2,
                        "open_protective_orders_count": 0,
                        "offline_protective_fill_detected": True,
                        "triggered_protective_order_ids_count": 1,
                        "recommended_action": "REVIEW_PROTECTIVE_OUTCOME",
                    }
                ],
            },
            "real_strategy_recovery": {
                "version": 1,
                "status": "ATTENTION",
                "items_count": 1,
                "summary": "Recovery attention required.",
                "items": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "instance_id": "inst-1",
                        "reconcile_status": "PROTECTIVE_TRIGGERED_OFFLINE",
                        "safe_to_resume": False,
                        "owned_confidence": 0.0,
                        "external_mutation_detected": False,
                        "snapshot_freshness_status": "FRESH",
                        "snapshot_age_sec": 5.0,
                        "state_age_sec": 300.0,
                        "protective_status": "TRIGGERED_OFFLINE",
                        "offline_protective_fill_detected": True,
                        "triggered_protective_order_ids_count": 1,
                        "recommended_action": "REVIEW_PROTECTIVE_OUTCOME",
                        "details": {},
                    }
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-29T00:00:00Z", status=status))

        self.assertIn("offline_protective_fill_detected=True", out)
        self.assertIn("triggered_protective_order_ids_count=1", out)
        self.assertIn("snapshot_freshness_status=FRESH", out)
        self.assertIn("reconcile_status=PROTECTIVE_TRIGGERED_OFFLINE", out)