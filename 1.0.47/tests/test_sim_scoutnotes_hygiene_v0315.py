from contracts.scoutnotes import ScoutNote
from sim.scoutnotes_engine import ScoutNotesEngine, ScoutNotesHygiene


def test_scoutnotes_ttl_suppresses_expired_notes() -> None:
    hygiene = ScoutNotesHygiene(dedupe_window_seconds=30, max_notes_per_cycle=5)

    old_note = ScoutNote(
        timestamp_utc="2026-02-20T00:00:00+00:00",
        scope="GLOBAL",
        regime_summary="snapshot=NO_SNAPSHOT, latency_ms=n/a",
        key_metrics_snapshot={"snapshot_state": "NO_SNAPSHOT", "events_seen": 0},
        anomaly_flags=["snapshot_not_ok"],
        confidence_level=20,
        ttl_seconds=1,
        source="SIM_ADVISOR",
    )

    out = hygiene.filter(now_utc="2026-02-20T00:00:05+00:00", notes=[old_note])
    assert out == []


def test_scoutnotes_dedupe_suppresses_same_fingerprint_within_window() -> None:
    hygiene = ScoutNotesHygiene(dedupe_window_seconds=60, max_notes_per_cycle=5)

    n1 = ScoutNote(
        timestamp_utc="2026-02-20T00:00:00+00:00",
        scope="BTCUSDT",
        regime_summary="snapshot=OK, latency_ms=10",
        key_metrics_snapshot={"snapshot_state": "OK", "events_seen": 1, "latency_ms": 10},
        anomaly_flags=["no_price"],
        confidence_level=80,
        ttl_seconds=60,
        source="SIM_ADVISOR",
    )

    n2 = ScoutNote(
        timestamp_utc="2026-02-20T00:00:01+00:00",
        scope="BTCUSDT",
        regime_summary="snapshot=OK, latency_ms=10",
        key_metrics_snapshot={"snapshot_state": "OK", "events_seen": 1, "latency_ms": 10},
        anomaly_flags=["no_price"],
        confidence_level=80,
        ttl_seconds=60,
        source="SIM_ADVISOR",
    )

    out1 = hygiene.filter(now_utc="2026-02-20T00:00:00+00:00", notes=[n1])
    out2 = hygiene.filter(now_utc="2026-02-20T00:00:10+00:00", notes=[n2])

    assert len(out1) == 1
    assert out2 == []


def test_scoutnotes_anti_spam_caps_notes_per_cycle() -> None:
    hygiene = ScoutNotesHygiene(dedupe_window_seconds=0, max_notes_per_cycle=2)

    notes = [
        ScoutNote(
            timestamp_utc="2026-02-20T00:00:00+00:00",
            scope=f"S{i}",
            regime_summary="snapshot=OK, latency_ms=0",
            key_metrics_snapshot={"snapshot_state": "OK", "events_seen": 0},
            anomaly_flags=["no_price"],
            confidence_level=80,
            ttl_seconds=60,
            source="SIM_ADVISOR",
        )
        for i in range(10)
    ]

    out = hygiene.filter(now_utc="2026-02-20T00:00:00+00:00", notes=notes)
    assert len(out) == 2


def test_engine_is_deterministic_for_same_observation_and_time() -> None:
    eng1 = ScoutNotesEngine.default()
    eng2 = ScoutNotesEngine.default()

    obs = {
        "snapshot_state": "OK",
        "events_seen": 1,
        "latency_ms": 10,
        "symbol": "BTCUSDT",
    }

    now = "2026-02-20T00:00:00+00:00"
    e1 = eng1.to_events(now_utc=now, sim_observation=obs)
    e2 = eng2.to_events(now_utc=now, sim_observation=obs)

    assert [x.to_dict() for x in e1] == [x.to_dict() for x in e2]