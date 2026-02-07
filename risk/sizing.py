"""
risk/sizing.py

Qëllimi:
- Llogaritja e madhësisë optimale të pozicionit.
- Risk-i i fikuar, Kelly formula, etj.
"""

from __future__ import annotations

from typing import Optional
from src.config import Config


class PositionSizer:
    """Llogarit madhësinë e pozicioneve."""

    @staticmethod
    def fixed_lot_size(volume: Optional[float] = None) -> float:
        """Kthen madhësinë fikse të lot-it."""
        return volume or Config.DEFAULT_VOLUME

    @staticmethod
    def risk_based_size(
        account_balance: float,
        risk_percent: float = 1.0,
        sl_points: int = None,
    ) -> float:
        """
        Llogarit madhësinë bazuar në risk-in e aftë.

        Args:
            account_balance: bilancin e llogarisë në USD
            risk_percent: përqindje e balancit që duhet të rriskohet (p.sh. 1%)
            sl_points: distanca e stop-loss në points

        Returns:
            madhësia e lot-it
        """
        if sl_points is None:
            sl_points = Config.SL_POINTS

        # Risk në USD
        risk_usd = account_balance * (risk_percent / 100.0)

        # Për XAUUSD, 1 lot = 100 oz, 1 point = 0.01
        # Prandaj: loss_per_point = 1 lot * 100 oz * 0.01 = 1 USD per point
        # Formula: volume = risk_usd / (sl_points * loss_per_point_per_lot)
        # = risk_usd / sl_points (për XAUUSD)
        volume = risk_usd / sl_points

        return max(0.01, volume)  # Min 0.01 lot

    @staticmethod
    def kelly_criterion(
        win_rate: float,
        avg_win: float,
        avg_loss: float,
    ) -> float:
        """
        Llogarit përqindjen optimal të risqit sipas Kelly Criterion.

        Args:
            win_rate: përqindja e trade-ve fitimprurëse (0-1)
            avg_win: fitimi mesatar për trade fitimprurëse
            avg_loss: humbja mesatare për trade humburese

        Returns:
            përqindja optimale e risqit (0-1)
        """
        if avg_loss <= 0:
            return 0.0

        loss_rate = 1 - win_rate
        kelly_f = (win_rate * avg_win - loss_rate * avg_loss) / avg_win

        # Kufizoj në 0-50% (full Kelly mund të jetë shumë agresiv)
        return max(0.0, min(0.5, kelly_f))

    @staticmethod
    def validate_size(volume: float, max_volume: float = 10.0) -> float:
        """Valido madhësinë (min 0.01, max max_volume)."""
        return max(0.01, min(max_volume, volume))
