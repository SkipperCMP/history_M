import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveRealStrategyPanelsV1031(unittest.TestCase):
    def test_dashboard_includes_real_strategy_instance_and_recovery_panels(self):
        status = {
            "real_strategy_operator_summary": {
                "version": 1,
                "status": "ATTENTION",
                "instances_count": 1,
                "attention_count": 2,
                "safe_to_resume_count": 0,
                "protection_alerts_count": 1,
                "recovery_alerts_count": 1,
                "summary": "REAL strategy attention required: ownership=0, protection=1, recovery=1.",
                "recommended_operator_action": "RUN_RECONCILE_BEFORE_RESUME",
            },
            "real_strategy_instances": {
                "version": 1,
                "status": "OK",
                "instances_count": 1,
                "summary": "Persisted REAL strategy instances: 1",
                "items": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "instance_id": "inst-1",
                        "state": "ENTERING",
                        "safe_to_resume": False,
                        "owned_assets_count": 3,
                        "owned_orders_count": 0,
                        "protective_orders_count": 2,
                    }
                ],
            },
            "real_strategy_protection": {
                "version": 1,
                "status": "ATTENTION",
                "items_count": 1,
                "summary": "Protection attention required.",
                "items": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "instance_id": "inst-1",
                        "state": "ENTERING",
                        "protection_status": "MISSING",
                        "protective_orders_count": 2,
                        "open_protective_orders_count": 0,
                        "recommended_action": "RESTORE_PROTECTION",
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
                        "reconcile_status": "PENDING",
                        "safe_to_resume": False,
                        "owned_confidence": 0.0,
                        "external_mutation_detected": False,
                        "recommended_action": "RUN_RECONCILE_BEFORE_RESUME",
                    }
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-28T10:00:00Z", status=status))

        self.assertIn("### REAL Strategy Summary", out)
        self.assertIn("=== MontrixBot :: REAL Strategy Operator Summary (read-only) ===", out)
        self.assertIn("attention_count:             2", out)
        self.assertIn("protection_alerts_count:     1", out)
        self.assertIn("recovery_alerts_count:       1", out)
        self.assertIn("recommended_operator_action: RUN_RECONCILE_BEFORE_RESUME", out)

        self.assertIn("### REAL Strategy Instances", out)
        self.assertIn("=== MontrixBot :: REAL Strategy Instances (read-only) ===", out)
        self.assertIn("instances_count:             1", out)
        self.assertIn("strategy_id=rocket_2_anchors instance_id=inst-1 state=ENTERING safe_to_resume=False", out)
        self.assertIn("protective_orders_count=2", out)

        self.assertIn("### REAL Strategy Protection", out)
        self.assertIn("=== MontrixBot :: REAL Strategy Protection (read-only) ===", out)
        self.assertIn("protection_status=MISSING", out)
        self.assertIn("recommended_action=RESTORE_PROTECTION", out)

        self.assertIn("### REAL Strategy Recovery", out)
        self.assertIn("=== MontrixBot :: REAL Strategy Recovery (read-only) ===", out)
        self.assertIn("items_count:                 1", out)
        self.assertIn("reconcile_status=PENDING", out)
        self.assertIn("recommended_action=RUN_RECONCILE_BEFORE_RESUME", out)