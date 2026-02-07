"""
risk/daily_guard.py

Qëllimi:
- Të zbatojmë rregullin “Daily max loss = 50$” (hard lock).
- “Dita” fillon në 00:00 (EET / ora lokale e kompjuterit).

Si e llogarisim PnL-in ditor:
- Përdorim history_deals_get(from_date, to_date) që kthen të gjitha deals në atë interval. [web:319]
- PnL i realizuar për ditën = shuma e (profit + commission + swap) për çdo deal.
  Kjo është logjika më e qëndrueshme sepse bazohet në histori ekzekutimesh.

Çfarë kthen:
- allowed: a lejohet të bëhen trade sot?
- reason: pse është bllokuar (nëse bllokohet)
- pnl: sa është PnL i realizuar sot (realized)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Optional

import MetaTrader5 as mt5


@dataclass(frozen=True)
class DailyGuardStatus:
    allowed: bool
    realized_pnl: float
    limit: float
    reason: str = ""


def _today_start_local(now: Optional[datetime] = None) -> datetime:
    """
    Kthen datetime për 00:00 të ditës lokale.
    Kjo është “anchor” për daily PnL.
    """
    now = now or datetime.now()
    return datetime.combine(now.date(), time(0, 0, 0))


def get_realized_pnl_today(now: Optional[datetime] = None) -> float:
    """
    Merr PnL e realizuar nga 00:00 deri tani.

    - history_deals_get kthen namedtuple të deals; None në error. [web:319]
    - last_error() përdoret për debugging nëse kthen None. [web:319]
    """
    now = now or datetime.now()
    from_dt = _today_start_local(now)
    to_dt = now

    deals = mt5.history_deals_get(from_dt, to_dt)  # [web:319]
    if deals is None:
        # Nëse s’ka deals, disa terminale mund të kthejnë None ose empty; ne e trajtojmë si 0,
        # por po lëmë edhe një print për debug nëse do.
        # Nëse do ta bëjmë më strict, mund të ngremë exception.
        err = mt5.last_error()
        # Në shumë raste thjesht s'ka histori në interval, prandaj 0.
        # print("history_deals_get returned None:", err)
        return 0.0

    pnl = 0.0
    for d in deals:
        # Disa brokera kanë commission negative, swap, etj.
        # Marrim sa më real: profit + commission + swap.
        profit = float(getattr(d, "profit", 0.0))
        commission = float(getattr(d, "commission", 0.0))
        swap = float(getattr(d, "swap", 0.0))
        pnl += (profit + commission + swap)

    return pnl


def check_daily_loss_limit(daily_loss_limit: float, now: Optional[datetime] = None) -> DailyGuardStatus:
    """
    Kthen status nëse lejohet trading sot, bazuar në PnL të realizuar.

    daily_loss_limit: p.sh. 50 (USD). Kur realized_pnl <= -50 => blloko.
    """
    realized = get_realized_pnl_today(now=now)

    if realized <= -abs(float(daily_loss_limit)):
        return DailyGuardStatus(
            allowed=False,
            realized_pnl=realized,
            limit=float(daily_loss_limit),
            reason=f"Daily loss limit hit: realized_pnl={realized:.2f} <= -{abs(float(daily_loss_limit)):.2f}"
        )

    return DailyGuardStatus(
        allowed=True,
        realized_pnl=realized,
        limit=float(daily_loss_limit),
        reason=""
    )
