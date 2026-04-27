import tempfile
import unittest

from real.strategy_allocator import (
    CapitalReservation,
    available_capital,
    list_reservations,
    reserve_capital,
)


class TestStrategyAllocatorHardeningV1042(unittest.TestCase):
    def test_reserve_capital_upserts_same_instance_without_double_counting(self):
        with tempfile.TemporaryDirectory() as td:
            ok, details = reserve_capital(
                runtime_root=td,
                reservation=CapitalReservation(
                    strategy_id="rocket_2_anchors",
                    instance_id="inst-1",
                    amount_quote=25.0,
                    reserve_reason="ENTRY",
                    ts_utc="2026-03-29T12:00:00Z",
                ),
                equity_quote=100.0,
            )
            self.assertTrue(ok)
            self.assertEqual(details["reason_code"], "OK")
            self.assertEqual(len(list_reservations(td)), 1)
            self.assertEqual(available_capital(runtime_root=td, equity_quote=100.0), 75.0)

            ok, details = reserve_capital(
                runtime_root=td,
                reservation=CapitalReservation(
                    strategy_id="rocket_2_anchors",
                    instance_id="inst-1",
                    amount_quote=40.0,
                    reserve_reason="ENTRY_REPRICE",
                    ts_utc="2026-03-29T12:01:00Z",
                ),
                equity_quote=100.0,
            )
            self.assertTrue(ok)
            self.assertEqual(details["reason_code"], "OK")
            self.assertEqual(len(list_reservations(td)), 1)
            self.assertEqual(list_reservations(td)[0].amount_quote, 40.0)
            self.assertEqual(available_capital(runtime_root=td, equity_quote=100.0), 60.0)

    def test_reserve_capital_rejects_same_instance_for_different_strategy(self):
        with tempfile.TemporaryDirectory() as td:
            ok, _ = reserve_capital(
                runtime_root=td,
                reservation=CapitalReservation(
                    strategy_id="rocket_2_anchors",
                    instance_id="inst-2",
                    amount_quote=20.0,
                    reserve_reason="ENTRY",
                    ts_utc="2026-03-29T12:00:00Z",
                ),
                equity_quote=100.0,
            )
            self.assertTrue(ok)

            ok, details = reserve_capital(
                runtime_root=td,
                reservation=CapitalReservation(
                    strategy_id="another_strategy",
                    instance_id="inst-2",
                    amount_quote=10.0,
                    reserve_reason="ENTRY",
                    ts_utc="2026-03-29T12:02:00Z",
                ),
                equity_quote=100.0,
            )
            self.assertFalse(ok)
            self.assertEqual(details["reason_code"], "RESERVE_INSTANCE_STRATEGY_MISMATCH")