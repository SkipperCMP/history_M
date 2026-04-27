from __future__ import annotations

from dataclasses import dataclass

from core.status_service import EventsResult, StatusResult
from sim.data_sources.market_hints import MarketHints
from sim.data_sources.scenario_market_hints import ScenarioMarketHintsProvider
from sim.passive_sim import PassiveSim


class _DummyClock:
    def now_utc_iso(self) -> str:
        return "2026-02-20T00:00:00+00:00"


@dataclass(frozen=True)
class _DummyServices:
    clock: _DummyClock


class _DummyStatus:
    def get_latest_snapshot(self) -> StatusResult:
        # No snapshot: simplest safe path.
        return StatusResult(snapshot=None, reason_code="NO_SNAPSHOT")

    def get_recent_events(self, limit: int = 200) -> EventsResult:
        return EventsResult(events=[], reason_code="OK")


def test_scenario_market_hints_provider_is_deterministic_and_loops() -> None:
    p = ScenarioMarketHintsProvider(
        scenario=[
            MarketHints(symbol="BTCUSDT", price=100.0, ohlc={"open": 99, "high": 101, "low": 98, "close": 100, "tf": "1m"}),
            MarketHints(symbol="BTCUSDT", price=101.0, ohlc={"open": 100, "high": 102, "low": 99, "close": 101, "tf": "1m"}),
        ],
        loop=True,
    )

    h1 = p.get_hints()
    h2 = p.get_hints()
    h3 = p.get_hints()  # loops to start

    assert h1 is not None and h1.price == 100.0
    assert h2 is not None and h2.price == 101.0
    assert h3 is not None and h3.price == 100.0


def test_scenario_market_hints_provider_non_loop_exhausts_to_none() -> None:
    p = ScenarioMarketHintsProvider(
        scenario=[
            MarketHints(symbol="BTCUSDT", price=100.0, ohlc={"open": 99, "high": 101, "low": 98, "close": 100, "tf": "1m"}),
        ],
        loop=False,
    )

    assert p.get_hints() is not None
    assert p.get_hints() is None


def test_passive_sim_observation_includes_market_hints_when_provider_present() -> None:
    services = _DummyServices(clock=_DummyClock())
    status = _DummyStatus()

    p = ScenarioMarketHintsProvider(
        scenario=[
            MarketHints(
                symbol="BTCUSDT",
                price=42000.5,
                ohlc={"open": 41900.0, "high": 42100.0, "low": 41850.0, "close": 42000.5, "tf": "1m"},
            )
        ],
        loop=True,
    )

    ps = PassiveSim(services=services, status=status, market_hints=p)

    ev = ps.observe()
    assert ev.type == "SIM_OBSERVATION"
    assert ev.payload is not None
    assert ev.payload.get("payload_version") == 2

    # Market hints are optional; if present they must be included correctly.
    assert ev.payload.get("symbol") == "BTCUSDT"
    assert ev.payload.get("price") == 42000.5
    assert isinstance(ev.payload.get("ohlc"), dict)
    assert ev.payload["ohlc"].get("tf") == "1m"