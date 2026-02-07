"""
mt5/market_data.py

Qëllimi:
- Marrja e të dhënave të tregut (candles, ticks, rates).
- Abstraksion për të dhënat e MT5.
"""

from __future__ import annotations

from typing import Optional
import pandas as pd
import MetaTrader5 as mt5

from src.config import Config


class MarketData:
    """Marrja dhe përpunimi i të dhënave të tregut."""

    @staticmethod
    def get_rates(
        symbol: str,
        timeframe: int,
        bars: int = 100,
    ) -> Optional[pd.DataFrame]:
        """
        Merr rates (OHLC) nga MT5.

        Args:
            symbol: p.sh. "XAUUSD"
            timeframe: mt5.TIMEFRAME_M1, TIMEFRAME_M5, etj.
            bars: sa barë të merr

        Returns:
            DataFrame me kolona: time, open, high, low, close, tick_volume, spread, real_volume
        """
        rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)
        if rates is None:
            print(
                f"copy_rates_from_pos failed for {symbol}: {mt5.last_error()}")
            return None

        df = pd.DataFrame(rates)
        if df.empty:
            print(f"No rates returned for {symbol}")
            return None

        df["time"] = pd.to_datetime(df["time"], unit="s")
        return df

    @staticmethod
    def get_tick(symbol: str) -> Optional[dict]:
        """Merr çmimin aktual (bid/ask/spread) të simbolit."""
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            print(f"symbol_info_tick({symbol}) failed: {mt5.last_error()}")
            return None

        return {
            "bid": float(tick.bid),
            "ask": float(tick.ask),
            "last": float(tick.last) if hasattr(tick, 'last') else None,
            "volume": int(tick.volume) if hasattr(tick, 'volume') else 0,
            "time": tick.time,
        }

    @staticmethod
    def get_spread(symbol: str) -> Optional[float]:
        """Merr spread-in e simbolit në points."""
        rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M1, 0, 1)
        if rates is None or len(rates) == 0:
            return None

        return float(rates[0]["spread"])

    @staticmethod
    def get_high_low_range(
        symbol: str,
        timeframe: int,
        bars: int = 10,
    ) -> Optional[tuple[float, float]]:
        """
        Merr highest high dhe lowest low të fundit të 'bars' barëve.

        Returns:
            (highest_high, lowest_low) ose None nëse ka error
        """
        df = MarketData.get_rates(symbol, timeframe, bars)
        if df is None or df.empty:
            return None

        # Përdor barit 2 deri në 2+bars (bar 0 dhe 1 janë aktualit)
        if len(df) < 2:
            return None

        window = df.iloc[2:2 + bars]
        if window.empty:
            return None

        high = float(window["high"].max())
        low = float(window["low"].min())
        return (high, low)

    @staticmethod
    def get_last_close(symbol: str, timeframe: int) -> Optional[float]:
        """Merr mbylljen e bar-it të fundit të mbyllur (index 1)."""
        df = MarketData.get_rates(symbol, timeframe, bars=2)
        if df is None or len(df) < 2:
            return None

        return float(df.iloc[1]["close"])
