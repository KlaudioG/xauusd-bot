"""
risk/sizing.py

Pozicion-sizing i bazuar në risk:
- Lot-i llogaritet sipas humbjes maksimale të pranueshme për trade.
- Formula përdor stop distance (në price units) dhe tick value/size nga simboli.
"""

from __future__ import annotations

import math

from infra.mt5_compat import mt5


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _round_to_step(value: float, step: float) -> float:
    if step <= 0:
        return value
    return math.floor(value / step) * step


def calculate_risk_based_lot(
    symbol: str,
    equity: float,
    risk_pct: float,
    entry_price: float,
    stop_price: float,
    min_lot: float,
    max_lot: float,
    lot_step: float,
) -> float:
    """
    Kthen lot size bazuar në risk.

    risk_amount_usd = equity * risk_pct/100
    loss_per_1lot = (stop_distance / tick_size) * tick_value
    lot = risk_amount_usd / loss_per_1lot
    """
    info = mt5.symbol_info(symbol)
    if info is None:
        return min_lot

    tick_size = float(getattr(info, "trade_tick_size", 0.0) or 0.0)
    tick_value = float(getattr(info, "trade_tick_value", 0.0) or 0.0)

    # fallback robust nëse broker nuk kthen tick_value të përdorshëm.
    if tick_size <= 0:
        tick_size = float(getattr(info, "point", 0.0) or 0.0)
    if tick_size <= 0:
        return min_lot

    stop_distance = abs(float(entry_price) - float(stop_price))
    if stop_distance <= 0:
        return min_lot

    risk_amount = float(equity) * (float(risk_pct) / 100.0)
    if risk_amount <= 0:
        return min_lot

    if tick_value <= 0:
        # fallback konservativ: përpiqemi të mos mbivlerësojmë lotin.
        tick_value = 1.0

    loss_per_1lot = (stop_distance / tick_size) * tick_value
    if loss_per_1lot <= 0:
        return min_lot

    raw_lot = risk_amount / loss_per_1lot
    rounded = _round_to_step(raw_lot, lot_step)
    return _clamp(rounded, min_lot, max_lot)
