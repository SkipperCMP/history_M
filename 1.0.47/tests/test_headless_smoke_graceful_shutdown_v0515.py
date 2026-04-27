import unittest

from scripts.headless_smoke import GracefulShutdownProtocol
from contracts.events import EventType, SystemShutdownReasonCode, SystemCorrelationId


class TestGracefulShutdownProtocolV0515(unittest.TestCase):
    def test_idempotent_requested_and_completed(self):
        p = GracefulShutdownProtocol(correlation_id=SystemCorrelationId.CID_SYSTEM_SHUTDOWN.value)

        e1 = p.ensure_requested(now_utc="2026-02-27T00:00:00+00:00")
        e2 = p.ensure_requested(now_utc="2026-02-27T00:00:01+00:00")
        self.assertEqual(len(e1), 1)
        self.assertEqual(len(e2), 0)
        self.assertEqual(e1[0].type, EventType.SYSTEM_SHUTDOWN.value)
        self.assertEqual(e1[0].reason_code, SystemShutdownReasonCode.SYSTEM_SHUTDOWN_REQUESTED.value)

        c1 = p.ensure_completed(now_utc="2026-02-27T00:00:02+00:00")
        c2 = p.ensure_completed(now_utc="2026-02-27T00:00:03+00:00")

        # First completion may include REQUESTED if it was missing; here it wasn't.
        self.assertEqual([e.reason_code for e in c1], [SystemShutdownReasonCode.SYSTEM_SHUTDOWN_COMPLETED.value])
        self.assertEqual(len(c2), 0)