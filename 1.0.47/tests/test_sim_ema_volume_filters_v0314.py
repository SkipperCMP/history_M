from sim.indicators.ema import EMA
from sim.filters.volume import VolumeFilter


def test_ema_is_deterministic_for_same_sequence() -> None:
    ema1 = EMA(period=3)
    ema2 = EMA(period=3)

    seq = [10.0, 11.0, 12.0, 11.0, 13.0]
    out1 = [ema1.update(x) for x in seq]
    out2 = [ema2.update(x) for x in seq]

    assert out1 == out2


def test_ema_raises_on_bad_period() -> None:
    ema = EMA(period=0)
    try:
        ema.update(1.0)
        assert False, "expected ValueError"
    except ValueError:
        assert True


def test_volume_filter_threshold() -> None:
    vf = VolumeFilter(min_volume=100.0)

    assert vf.allow(100.0) is True
    assert vf.allow(150.0) is True
    assert vf.allow(99.9) is False