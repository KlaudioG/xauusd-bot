from strategy.signals import MarketSnapshot, decide_signal
from src.config import load_settings


def test_decide_signal_buy_when_all_filters_align():
    settings = load_settings("config/settings.yaml")
    snap = MarketSnapshot(
        trend_5m="up",
        trend_15m="up",
        rsi_1m=60.0,
        breakout_side="buy",
        atr_points_1m=120.0,
        spread_points_1m=10,
        entry_ref=2500.0,
    )

    sig = decide_signal(snap, settings)
    assert sig is not None
    assert sig.side == "buy"


def test_decide_signal_none_on_bad_spread():
    settings = load_settings("config/settings.yaml")
    snap = MarketSnapshot(
        trend_5m="up",
        trend_15m="up",
        rsi_1m=65.0,
        breakout_side="buy",
        atr_points_1m=120.0,
        spread_points_1m=settings.risk.max_spread_points + 5,
        entry_ref=2500.0,
    )

    assert decide_signal(snap, settings) is None
