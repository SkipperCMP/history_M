import tempfile
import unittest

from real.strategy_runtime import StrategyInstanceState, StrategyProtectiveOrderLink, StrategyRecoveryView
from real.strategy_state_store import save_instance_state
from scripts.build_snapshot import (
    _build_real_strategy_instances_status,
    _build_real_strategy_operator_summary_status,
    _build_real_strategy_protection_status,
    _build_real_strategy_recovery_status,
)


class TestBuildSnapshotRealStrategySurfacesV1031(unittest.TestCase):
    def test_builds_real_strategy_state_and_recovery_surfaces_from_state_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            save_instance_state(
                tmp,
                StrategyInstanceState(
                    instance_id="inst-1",
                    strategy_id="rocket_2_anchors",
                    state="ENTERING",
                    symbols={"rocket": "ETHUSDT", "anchor_a": "BTCUSDT", "anchor_b": "BNBUSDT"},
                    owned_assets=["ETH", "BTC", "BNB"],
                    protective_orders=[
                        StrategyProtectiveOrderLink(
                            parent_leg_id="rocket",
                            symbol="ETHUSDT",
                            protective_role="STOP",
                            client_order_id="mb:rocket_2_anchors:inst-1:rocket:STOP:1",
                            status="PLANNED",
                            parent_client_order_id="mb:rocket_2_anchors:inst-1:rocket:ENTRY:1",
                        ),
                        StrategyProtectiveOrderLink(
                            parent_leg_id="rocket",
                            symbol="ETHUSDT",
                            protective_role="TP",
                            client_order_id="mb:rocket_2_anchors:inst-1:rocket:TP:1",
                            status="PLANNED",
                            parent_client_order_id="mb:rocket_2_anchors:inst-1:rocket:ENTRY:1",
                        ),
                    ],
                    recovery=StrategyRecoveryView(
                        reconcile_status="PENDING",
                        safe_to_resume=False,
                        owned_confidence=0.0,
                        external_mutation_detected=False,
                        recommended_action="RUN_RECONCILE_BEFORE_RESUME",
                        details={
                            "source": "strategy_instance_seed",
                            "protective_status": "MISSING",
                            "protective_orders_count": 2,
                            "open_protective_orders_count": 0,
                            "missing_protective_order_ids": [
                                "mb:rocket_2_anchors:inst-1:rocket:STOP:1",
                                "mb:rocket_2_anchors:inst-1:rocket:TP:1",
                            ],
                        },
                    ),
                    last_updated_utc="2026-03-28T10:00:00Z",
                ),
            )

            inst = _build_real_strategy_instances_status(tmp)
            summary = _build_real_strategy_operator_summary_status(tmp)
            prot = _build_real_strategy_protection_status(tmp)
            rec = _build_real_strategy_recovery_status(tmp)

            self.assertEqual(inst["status"], "OK")
            self.assertEqual(inst["instances_count"], 1)
            self.assertEqual(inst["items"][0]["instance_id"], "inst-1")
            self.assertEqual(inst["items"][0]["protective_orders_count"], 2)
            self.assertFalse(inst["items"][0]["safe_to_resume"])

            self.assertEqual(summary["status"], "ATTENTION")
            self.assertEqual(summary["instances_count"], 1)
            self.assertEqual(summary["attention_count"], 2)
            self.assertEqual(summary["safe_to_resume_count"], 0)
            self.assertEqual(summary["protection_alerts_count"], 1)
            self.assertEqual(summary["recovery_alerts_count"], 1)
            self.assertEqual(summary["recommended_operator_action"], "RUN_RECONCILE_BEFORE_RESUME")

            self.assertEqual(prot["status"], "ATTENTION")
            self.assertEqual(prot["items_count"], 1)
            self.assertEqual(prot["items"][0]["protection_status"], "MISSING")
            self.assertEqual(prot["items"][0]["protective_orders_count"], 2)

            self.assertEqual(rec["status"], "ATTENTION")
            self.assertEqual(rec["items_count"], 1)
            self.assertEqual(rec["items"][0]["reconcile_status"], "PENDING")
            self.assertEqual(rec["items"][0]["recommended_action"], "RUN_RECONCILE_BEFORE_RESUME")