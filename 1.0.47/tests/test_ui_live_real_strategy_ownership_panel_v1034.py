import unittest

from contracts.snapshots import CoreSnapshot
from ui.widgets.live_dashboard import render_live_dashboard


class TestUiLiveRealStrategyOwnershipPanelV1034(unittest.TestCase):
    def test_dashboard_includes_real_strategy_ownership_panel(self):
        status = {
            "real_strategy_instances": {
                "version": 1,
                "status": "OK",
                "instances_count": 1,
                "summary": "Persisted REAL strategy instances: 1",
                "items": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "instance_id": "inst-1",
                        "state": "ACTIVE",
                        "owner_type": "STRATEGY",
                        "ownership_status": "OWNED",
                        "takeover_required": False,
                        "safe_to_resume": True,
                        "owned_assets_count": 3,
                        "owned_orders_count": 1,
                    }
                ],
            },
            "real_strategy_ownership": {
                "version": 1,
                "status": "OK",
                "items_count": 1,
                "summary": "Ownership metadata ready.",
                "items": [
                    {
                        "strategy_id": "rocket_2_anchors",
                        "instance_id": "inst-1",
                        "owner_type": "STRATEGY",
                        "owner_strategy_id": "rocket_2_anchors",
                        "owner_instance_id": "inst-1",
                        "ownership_status": "OWNED",
                        "takeover_required": False,
                    }
                ],
            },
        }

        out = render_live_dashboard(CoreSnapshot(ts_utc="2026-03-28T12:00:00Z", status=status))

        self.assertIn("### REAL Strategy Ownership", out)
        self.assertIn("=== MontrixBot :: REAL Strategy Ownership (read-only) ===", out)
        self.assertIn("items_count:                 1", out)
        self.assertIn("owner_type=STRATEGY ownership_status=OWNED takeover_required=False", out)