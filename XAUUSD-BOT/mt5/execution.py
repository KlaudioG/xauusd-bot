"""
mt5/execution.py

Qëllimi:
- Ekzekutim orders në MT5 me default FOK + fallback.
- Hapje market order (BUY/SELL).
- Mbyllje pozicioni me position=ticket.
- Mbyllje e të gjitha pozicioneve (për daily stop / emergency).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

import MetaTrader5 as mt5
from infra.mt5_compat import mt5


DEFAULT_FILLING_CANDIDATES: Sequence[int] = (
    mt5.ORDER_FILLING_FOK,
    mt5.ORDER_FILLING_IOC,
    mt5.ORDER_FILLING_RETURN,
    mt5.ORDER_FILLING_BOC,
)


@dataclass(frozen=True)
class OrderResult:
    ok: bool
    retcode: int
    comment: str
    request_id: int | None
    order: int | None
    deal: int | None


def _order_send_with_filling_fallback(
    base_request: dict,
    filling_candidates: Sequence[int] = DEFAULT_FILLING_CANDIDATES,
    verbose: bool = False,
):
