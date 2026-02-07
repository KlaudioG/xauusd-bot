"""
strategy/indicators.py

Qëllimi:
- Indikatorë teknikë zakonisht të përdorur: RSI, MACD, Stochastic, etj.
- Llogaritje të pavarura që mund të përdoren në sinjale.
"""

from __future__ import annotations

from typing import Optional
import pandas as pd
import numpy as np


class Indicators:
    """Koleksioni i indikatorëve teknikë."""

    @staticmethod
    def rsi(series: pd.Series, period: int = 14) -> pd.Series:
        """
        Llogarit Relative Strength Index (RSI).

        Args:
            series: e dhënat (zakonisht close prices)
            period: periudha (default 14)

        Returns:
            Series me vlera RSI (0-100)
        """
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    @staticmethod
    def macd(
        series: pd.Series,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9,
    ) -> tuple[pd.Series, pd.Series, pd.Series]:
        """
        Llogarit MACD (Moving Average Convergence Divergence).

        Returns:
            (macd_line, signal_line, histogram)
        """
        ema_fast = series.ewm(span=fast, adjust=False).mean()
        ema_slow = series.ewm(span=slow, adjust=False).mean()

        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line

        return (macd_line, signal_line, histogram)

    @staticmethod
    def stochastic(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14,
        smooth_k: int = 3,
    ) -> tuple[pd.Series, pd.Series]:
        """
        Llogarit Stochastic Oscillator.

        Returns:
            (%K line, %D line)
        """
        lowest_low = low.rolling(window=period).min()
        highest_high = high.rolling(window=period).max()

        k_raw = 100 * (close - lowest_low) / (highest_high - lowest_low)
        k_line = k_raw.rolling(window=smooth_k).mean()
        d_line = k_line.rolling(window=smooth_k).mean()

        return (k_line, d_line)

    @staticmethod
    def bollinger_bands(
        series: pd.Series,
        period: int = 20,
        std_dev: float = 2.0,
    ) -> tuple[pd.Series, pd.Series, pd.Series]:
        """
        Llogarit Bollinger Bands.

        Returns:
            (upper_band, middle_band, lower_band)
        """
        middle = series.rolling(window=period).mean()
        std = series.rolling(window=period).std()

        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)

        return (upper, middle, lower)

    @staticmethod
    def atr(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14,
    ) -> pd.Series:
        """
        Llogarit Average True Range (ATR).

        Returns:
            Series me vlera ATR
        """
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()

        return atr

    @staticmethod
    def ema(series: pd.Series, period: int) -> pd.Series:
        """Llogarit Exponential Moving Average."""
        return series.ewm(span=period, adjust=False).mean()

    @staticmethod
    def sma(series: pd.Series, period: int) -> pd.Series:
        """Llogarit Simple Moving Average."""
        return series.rolling(window=period).mean()

    @staticmethod
    def roc(series: pd.Series, period: int = 12) -> pd.Series:
        """
        Llogarit Rate of Change (ROC).

        Formula: ((close - close_n_periods_ago) / close_n_periods_ago) * 100
        """
        return ((series - series.shift(period)) / series.shift(period)) * 100

    @staticmethod
    def volume_weighted_moving_average(
        close: pd.Series,
        volume: pd.Series,
        period: int = 20,
    ) -> pd.Series:
        """Llogarit Volume Weighted Moving Average (VWMA)."""
        return (close * volume).rolling(window=period).sum() / volume.rolling(
            window=period
        ).sum()
