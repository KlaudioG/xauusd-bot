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
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Literal

import pandas as pd
import MetaTrader5 as mt5


SignalSide = Literal["buy", "sell"]


@dataclass(frozen=True)
class Signal:
    side: SignalSide
    reason: str
    price_ref: float  # zakonisht close i bar-it të fundit të mbyllur


def _rates_to_df(rates) -> pd.DataFrame:
    """
    Konverton numpy array që kthen MT5 në DataFrame.
    copy_rates_from_pos kthen kolona:
    time, open, high, low, close, tick_volume, spread, real_volume. [web:124]
    """
    if rates is None:
        raise RuntimeError(f"Rates is None. last_error={mt5.last_error()}")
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
    closes = df["close"].astype(float)

    ema_fast = float(ema(closes, fast).iloc[1])
    ema_slow = float(ema(closes, slow).iloc[1])

    if ema_fast > ema_slow:
        return "up"
    if ema_fast < ema_slow:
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
    last_close = float(last["close"])
    last_spread = int(last["spread"])

    # Spread gate
    if last_spread > int(max_spread_points):
        return None

    window = df.iloc[2: 2 + lookback]  # 10 barët para last-closed
    hh = float(window["high"].max())
    ll = float(window["low"].min())

    if last_close > hh:
        return Signal(side="buy", reason=f"1m breakout up: close={last_close:.2f} > hh({lookback})={hh:.2f}", price_ref=last_close)
    if last_close < ll:
        return Signal(side="sell", reason=f"1m breakout down: close={last_close:.2f} < ll({lookback})={ll:.2f}", price_ref=last_close)

    return None


def generate_signal(symbol: str) -> Optional[Signal]:
    """
    Kombinon 5m trend filter + 1m breakout.

    Rregull:
- Në trend UP: prano vetëm BUY breakout
- Në trend DOWN: prano vetëm SELL breakout
- Në FLAT: s’bëjmë trade (më e sigurt për MVP)
    """
    trend = trend_filter_5m(symbol)

    sig = breakout_signal_1m(symbol, lookback=10, max_spread_points=10)

    if sig is None:
        return None

    if trend == "up" and sig.side == "buy":
        return sig
    if trend == "down" and sig.side == "sell":
        return sig

    return None
