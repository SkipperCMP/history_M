import unittest

from contracts.events import Event, EventType, SimScoutNoteReasonCode, SystemCorrelationId


class TestEventSimScoutNoteV0315(unittest.TestCase):
    def test_from_dict_accepts_valid_sim_scout_note(self):
        d = {
            "ts_utc": "2026-02-20T00:00:00+00:00",
            "type": EventType.SIM_SCOUT_NOTE.value,
            "reason_code": SimScoutNoteReasonCode.SIM_SCOUT_NOTE_PUBLISHED.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SIM_SCOUT_NOTE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
                "note": {
                    "timestamp_utc": "2026-02-20T00:00:00+00:00",
                    "scope": "BTCUSDT",
                    "regime_summary": "snapshot=OK, latency_ms=10",
                    "key_metrics_snapshot": {"snapshot_state": "OK", "events_seen": 1, "latency_ms": 10},
                    "anomaly_flags": ["no_price"],
                    "confidence_level": 80,
                    "ttl_seconds": 60,
                    "source": "SIM_ADVISOR",
                },
            },
        }

        ev = Event.from_dict(d)
        self.assertIsNotNone(ev)
        assert ev is not None
        self.assertEqual(ev.type, EventType.SIM_SCOUT_NOTE.value)

    def test_from_dict_rejects_missing_note(self):
        d = {
            "ts_utc": "2026-02-20T00:00:00+00:00",
            "type": EventType.SIM_SCOUT_NOTE.value,
            "reason_code": SimScoutNoteReasonCode.SIM_SCOUT_NOTE_PUBLISHED.value,
            "source": "SIM",
            "correlation_id": SystemCorrelationId.CID_SIM_SCOUT_NOTE.value,
            "why_not": None,
            "payload": {
                "payload_version": 1,
            },
        }
        self.assertIsNone(Event.from_dict(d))