"""
strategy/signals.py

Qëllimi:
- Të gjenerojmë sinjale të thjeshta për bot-in:
  1) 5m trend filter (vetëm tregto në drejtim të trendit)
  2) 1m breakout trigger (agresiv: lookback=10)

Pse përdorim copy_rates_from_pos:
- Kthen OHLC + spread + volumes në një array me kolona të emërtuara. [web:124]

Rregulla:
- Trend 5m: EMA_fast > EMA_slow -> UP, EMA_fast < EMA_slow -> DOWN.
- Entry 1m:
  - LONG nëse close (bar i fundit i mbyllur) > highest_high të 10 bar-eve para tij
  - SHORT nëse close (bar i fundit i mbyllur) < lowest_low të 10 bar-eve para tij
- Spread filter: mos entry nëse spread > max_spread (points), sepse spread është në rates. [web:124]
Strategji multi-filter për XAUUSD:
1) Trend alignment në 5m dhe 15m (EMA structure)
2) Momentum confirmation me RSI
3) Breakout confirmation në 1m
4) Volatility/spread safety gates

Objektivi: të ulim trade-t e dobëta dhe të rrisim probabilitetin që sinjali
vjen në një regjim tregu të favorshëm.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Literal
from typing import Literal, Optional

from infra.mt5_compat import mt5
import pandas as pd
import MetaTrader5 as mt5

from strategy.indicators import atr, ema, rsi
from src.config import Settings

SignalSide = Literal["buy", "sell"]


@dataclass(frozen=True)
class Signal:
    side: SignalSide
    reason: str
    price_ref: float  # zakonisht close i bar-it të fundit të mbyllur
    entry_ref: float
    atr_points: float
    spread_points: int


@dataclass(frozen=True)
class MarketSnapshot:
    trend_5m: str
    trend_15m: str
    rsi_1m: float
    breakout_side: Optional[SignalSide]
    atr_points_1m: float
    spread_points_1m: int
    entry_ref: float


def _rates_to_df(rates) -> pd.DataFrame:
    """
    Konverton numpy array që kthen MT5 në DataFrame.
    copy_rates_from_pos kthen kolona:
    time, open, high, low, close, tick_volume, spread, real_volume. [web:124]
    """
    if rates is None:
        raise RuntimeError(f"Rates is None. last_error={mt5.last_error()}")
        raise RuntimeError(
            f"copy_rates_from_pos returned None: {mt5.last_error()}")

    df = pd.DataFrame(rates)
    if df.empty:
        raise RuntimeError("Rates dataframe is empty.")

    df["time"] = pd.to_datetime(df["time"], unit="s")
    return df


def fetch_rates(symbol: str, timeframe: int, bars: int) -> pd.DataFrame:
    """
    Merr 'bars' candle nga MT5 duke filluar nga bar=0 (më i fundit) drejt së shkuarës. [web:124]
    """
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)  # [web:124]
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)
    return _rates_to_df(rates)


def ema(series: pd.Series, period: int) -> pd.Series:
    """
    EMA e thjeshtë me pandas ewm.
    """
    return series.ewm(span=period, adjust=False).mean()


def trend_filter_5m(symbol: str, fast: int = 20, slow: int = 50) -> str:
    """
    Kthen 'up', 'down', ose 'flat' bazuar në EMA në 5m.
    """
    # Marrim mjaft bars për EMA slow.
    df = fetch_rates(symbol, mt5.TIMEFRAME_M5, bars=max(200, slow + 50))

    # Përdorim bar-in e fundit të mbyllur: index 1 (sepse 0 është bar “current” në formim).


def _trend_from_df(df: pd.DataFrame, fast: int, slow: int) -> str:
    closes = df["close"].astype(float)
    fast_ema = float(ema(closes, fast).iloc[1])
    slow_ema = float(ema(closes, slow).iloc[1])

    ema_fast = float(ema(closes, fast).iloc[1])
    ema_slow = float(ema(closes, slow).iloc[1])

    if ema_fast > ema_slow:
    if fast_ema > slow_ema:
        return "up"
    if ema_fast < ema_slow:
    if fast_ema < slow_ema:
        return "down"
    return "flat"


def breakout_signal_1m(
    symbol: str,
    lookback: int = 10,
    max_spread_points: int = 10,
) -> Optional[Signal]:
    """
    Breakout agresiv në 1m.

    - Shikojmë bar-in e fundit të mbyllur (index 1).
    - Highest high / lowest low llogaritet nga bar-et 2..(lookback+1).
    - Spread e lexojmë nga bar-i i fundit i mbyllur (index 1). [web:124]
    """
    need_bars = lookback + 5  # pak buffer
    df = fetch_rates(symbol, mt5.TIMEFRAME_M1, bars=need_bars)

    last = df.iloc[1]  # bar i fundit i mbyllur


def _breakout_side(df_1m: pd.DataFrame, lookback: int) -> tuple[Optional[SignalSide], float]:
    last = df_1m.iloc[1]
    last_close = float(last["close"])
    last_spread = int(last["spread"])
    window = df_1m.iloc[2: 2 + lookback]

    # Spread gate
    if last_spread > int(max_spread_points):
        return None

    window = df.iloc[2: 2 + lookback]  # 10 barët para last-closed
    hh = float(window["high"].max())
    ll = float(window["low"].min())

    if last_close > hh:
        return Signal(side="buy", reason=f"1m breakout up: close={last_close:.2f} > hh({lookback})={hh:.2f}", price_ref=last_close)
        return "buy", last_close
    if last_close < ll:
        return Signal(side="sell", reason=f"1m breakout down: close={last_close:.2f} < ll({lookback})={ll:.2f}", price_ref=last_close)

    return None


def generate_signal(symbol: str) -> Optional[Signal]:
    """
    Kombinon 5m trend filter + 1m breakout.
        return "sell", last_close
    return None, last_close


def build_market_snapshot(symbol: str, settings: Settings) -> MarketSnapshot:
    # Marrim mjaft bare për EMA/ATR/RSI të stabilizuara.
    bars_1m = max(350, settings.strategy.breakout.lookback + 50)
    bars_5m = max(300, settings.strategy.trend.slow_ema + 80)
    bars_15m = max(300, settings.strategy.trend.higher_tf_slow_ema + 80)

    df_1m = fetch_rates(symbol, mt5.TIMEFRAME_M1, bars_1m)
    df_5m = fetch_rates(symbol, mt5.TIMEFRAME_M5, bars_5m)
    df_15m = fetch_rates(symbol, mt5.TIMEFRAME_M15, bars_15m)

    trend_5m = _trend_from_df(
        df_5m,
        settings.strategy.trend.fast_ema,
        settings.strategy.trend.slow_ema,
    )
    trend_15m = _trend_from_df(
        df_15m,
        settings.strategy.trend.higher_tf_fast_ema,
        settings.strategy.trend.higher_tf_slow_ema,
    )

    c1 = df_1m["close"].astype(float)
    h1 = df_1m["high"].astype(float)
    l1 = df_1m["low"].astype(float)

    rsi_1m = float(rsi(c1, settings.strategy.momentum.rsi_period).iloc[1])
    atr_1m = float(atr(h1, l1, c1, settings.risk.atr_period).iloc[1])

    last = df_1m.iloc[1]
    spread = int(last["spread"])

    breakout_side, entry_ref = _breakout_side(df_1m, settings.strategy.breakout.lookback)

    point = float(mt5.symbol_info(symbol).point)
    atr_points = atr_1m / point if point > 0 else 0.0

    return MarketSnapshot(
        trend_5m=trend_5m,
        trend_15m=trend_15m,
        rsi_1m=rsi_1m,
        breakout_side=breakout_side,
        atr_points_1m=atr_points,
        spread_points_1m=spread,
        entry_ref=entry_ref,
    )


def decide_signal(snapshot: MarketSnapshot, settings: Settings) -> Optional[Signal]:
    # Safety gate 1: spread shumë i lartë -> skip.
    if snapshot.spread_points_1m > settings.risk.max_spread_points:
        return None

    Rregull:
- Në trend UP: prano vetëm BUY breakout
- Në trend DOWN: prano vetëm SELL breakout
- Në FLAT: s’bëjmë trade (më e sigurt për MVP)
    """
    trend = trend_filter_5m(symbol)
    # Safety gate 2: volatilitet shumë i ulët -> breakout pa fuqi.
    if snapshot.atr_points_1m < settings.risk.min_atr_points:
        return None

    sig = breakout_signal_1m(symbol, lookback=10, max_spread_points=10)
    # Duhet detyrimisht breakout trigger.
    if snapshot.breakout_side is None:
        return None

    if sig is None:
        # Trend alignment: të paktën 5m dhe 15m në të njëjtin drejtim.
    if snapshot.trend_5m != snapshot.trend_15m:
        return None

    if trend == "up" and sig.side == "buy":
        return sig
    if trend == "down" and sig.side == "sell":
        return sig
    # Momentum confirmation me RSI.
    if snapshot.breakout_side == "buy":
        if snapshot.trend_5m != "up":
            return None
        if snapshot.rsi_1m < settings.strategy.momentum.rsi_long_min:
            return None
        return Signal(
            side="buy",
            reason=(
                f"Aligned uptrend(5m+15m), breakout up, RSI={snapshot.rsi_1m:.1f}, "
                f"ATRpts={snapshot.atr_points_1m:.1f}, spread={snapshot.spread_points_1m}"
            ),
            entry_ref=snapshot.entry_ref,
            atr_points=snapshot.atr_points_1m,
            spread_points=snapshot.spread_points_1m,
        )

    if snapshot.breakout_side == "sell":
        if snapshot.trend_5m != "down":
            return None
        if snapshot.rsi_1m > settings.strategy.momentum.rsi_short_max:
            return None
        return Signal(
            side="sell",
            reason=(
                f"Aligned downtrend(5m+15m), breakout down, RSI={snapshot.rsi_1m:.1f}, "
                f"ATRpts={snapshot.atr_points_1m:.1f}, spread={snapshot.spread_points_1m}"
            ),
            entry_ref=snapshot.entry_ref,
            atr_points=snapshot.atr_points_1m,
            spread_points=snapshot.spread_points_1m,
        )

    return None


def generate_signal(symbol: str, settings: Settings) -> Optional[Signal]:
    snapshot = build_market_snapshot(symbol, settings)
    return decide_signal(snapshot, settings)
