"""
risk/risk_engine.py

Kjo shtresë centralizon vendimet "a lejohet trade tani?".
E ndan qartë logjikën e riskut nga logjika e strategjisë.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str = ""


def can_trade_now(
    now: datetime,
    open_positions_count: int,
    trades_today: int,
    max_open_positions: int,
    max_trades_per_day: int,
    last_trade_at: datetime | None,
    cooldown_minutes: int,
) -> RiskDecision:
    if open_positions_count >= max_open_positions:
        return RiskDecision(False, f"max_open_positions reached ({open_positions_count})")

    if trades_today >= max_trades_per_day:
        return RiskDecision(False, f"max_trades_per_day reached ({trades_today})")

    if last_trade_at is not None and cooldown_minutes > 0:
        if now < last_trade_at + timedelta(minutes=cooldown_minutes):
            return RiskDecision(False, "cooldown active")

    return RiskDecision(True, "")
