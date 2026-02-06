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
from infra.mt5_compat import mt5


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
