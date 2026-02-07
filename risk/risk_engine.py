"""
risk/risk_engine.py

Qëllimi:
- Madhësie e plotë risk management: daily stops, margin checks, hedging, etj.
- Integron daily_guard + sizing + position limits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from datetime import datetime, time, timedelta

import MetaTrader5 as mt5

from src.config import Config
from mt5.connector import MT5Connector
from mt5.positions import PositionManager
from risk.daily_guard import check_daily_loss_limit, DailyGuardStatus
from risk.sizing import PositionSizer


@dataclass(frozen=True)
class RiskStatus:
    """Status i përgjithshëm të risk-it."""
    trading_allowed: bool
    reason: str = ""
    daily_losses: float = 0.0
    open_positions: int = 0
    margin_used_percent: float = 0.0
    account_balance: float = 0.0
    account_margin_free: float = 0.0


class RiskEngine:
    """Motori kryesor për risk management."""

    @staticmethod
    def check_trading_allowed(now: Optional[datetime] = None) -> RiskStatus:
        """Kontrollo nëse lejohet tregtimi sipas të gjithë rreziqeve."""
        now = now or datetime.now()

        # 1. Daily loss limit
        daily_status = check_daily_loss_limit(
            Config.DAILY_LOSS_LIMIT_USD, now=now)
        if not daily_status.allowed:
            return RiskStatus(
                trading_allowed=False,
                reason=f"Daily loss limit: {daily_status.reason}",
                daily_losses=daily_status.realized_pnl,
            )

        # 2. Open positions
        open_count = PositionManager.get_position_count()
        if open_count >= Config.MAX_OPEN_POSITIONS:
            return RiskStatus(
                trading_allowed=False,
                reason=f"Max open positions reached: {open_count}",
                open_positions=open_count,
            )

        # 3. Margin check
        account = mt5.account_info()
        if account:
            margin_used = (
                (account.margin / account.equity) * 100
                if account.equity > 0
                else 0
            )
            if margin_used > 80:  # Më shumë se 80% margin used
                return RiskStatus(
                    trading_allowed=False,
                    reason=f"High margin usage: {margin_used:.1f}%",
                    margin_used_percent=margin_used,
                    account_balance=account.balance,
                )

            return RiskStatus(
                trading_allowed=True,
                daily_losses=daily_status.realized_pnl,
                open_positions=open_count,
                margin_used_percent=margin_used,
                account_balance=account.balance,
                account_margin_free=account.margin_free,
            )

        return RiskStatus(
            trading_allowed=True,
            daily_losses=daily_status.realized_pnl,
            open_positions=open_count,
        )

    @staticmethod
    def get_suggested_lot_size(risk_percent: float = 1.0) -> float:
        """Merr madhësinë e rekomanduar të lot-it."""
        account = mt5.account_info()
        if not account:
            return Config.DEFAULT_VOLUME

        return PositionSizer.risk_based_size(
            account_balance=account.balance,
            risk_percent=risk_percent,
            sl_points=Config.SL_POINTS,
        )

    @staticmethod
    def get_risk_summary() -> dict:
        """Merr një përmbledhje të plot të risk-it."""
        status = RiskEngine.check_trading_allowed()
        positions = PositionManager.get_open_positions()
        account = mt5.account_info()

        return {
            "trading_allowed": status.trading_allowed,
            "reason": status.reason,
            "daily_losses": status.daily_losses,
            "open_positions": len(positions) if positions else 0,
            "total_open_profit": PositionManager.get_total_profit(),
            "account_balance": account.balance if account else 0.0,
            "account_equity": account.equity if account else 0.0,
            "margin_free": account.margin_free if account else 0.0,
            "margin_used_percent": status.margin_used_percent,
        }
