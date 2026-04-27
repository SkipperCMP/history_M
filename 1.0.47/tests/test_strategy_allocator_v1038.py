import tempfile
import unittest

from real.strategy_allocator import (
    CapitalReservation,
    available_capital,
    list_reservations,
    release_capital,
    reserve_capital,
    reserved_capital,
)


class TestStrategyAllocatorV1038(unittest.TestCase):
    def test_reserve_and_release_capital(self):
        with tempfile.TemporaryDirectory() as td:
            ok, details = reserve_capital(
                runtime_root=td,
                reservation=CapitalReservation(
                    strategy_id="rocket_2_anchors",
                    instance_id="inst-1",
                    amount_quote=25.0,
                    reserve_reason="ENTRY",
                    ts_utc="2026-03-28T12:00:00Z",
                ),
                equity_quote=100.0,
            )
            self.assertTrue(ok)
            self.assertEqual(details["reason_code"], "OK")
            self.assertEqual(len(list_reservations(td)), 1)
            self.assertEqual(reserved_capital(td), 25.0)
            self.assertEqual(available_capital(runtime_root=td, equity_quote=100.0), 75.0)

            release_capital(runtime_root=td, instance_id="inst-1")
            self.assertEqual(len(list_reservations(td)), 0)
            self.assertEqual(reserved_capital(td), 0.0)