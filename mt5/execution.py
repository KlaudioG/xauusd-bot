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
    last = None
    for fm in filling_candidates:
        req = dict(base_request)
        req["type_filling"] = fm
        res = mt5.order_send(req)  # [web:64]
        last = res

        if verbose:
            if res is None:
                print(
                    f"order_send filling={fm} -> None (last_error={mt5.last_error()})")
            else:
                print(
                    f"order_send filling={fm} -> retcode={res.retcode} comment={res.comment}")

        if res is not None and res.retcode in (mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_PLACED):
            return res
    return last


def place_market_order(
    symbol: str,
    side: str,  # "buy" ose "sell"
    volume: float,
    sl: Optional[float] = None,
    tp: Optional[float] = None,
    deviation: int = 20,
    magic: int = 0,
    comment: str = "",
    verbose: bool = False,
) -> OrderResult:
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        err = mt5.last_error()
        return OrderResult(False, -1, f"symbol_info_tick failed: {err}", None, None, None)

    side_l = side.lower().strip()
    if side_l not in ("buy", "sell"):
        return OrderResult(False, -1, f"Invalid side: {side}", None, None, None)

    order_type = mt5.ORDER_TYPE_BUY if side_l == "buy" else mt5.ORDER_TYPE_SELL
    price = float(tick.ask) if side_l == "buy" else float(tick.bid)

    base_request = {
        "action": mt5.TRADE_ACTION_DEAL,  # [web:64]
        "symbol": symbol,
        "volume": float(volume),
        "type": order_type,
        "price": price,
        "deviation": int(deviation),
        "magic": int(magic),
        "comment": str(comment),
        "type_time": mt5.ORDER_TIME_GTC,
    }

    if sl is not None:
        base_request["sl"] = float(sl)
    if tp is not None:
        base_request["tp"] = float(tp)

    res = _order_send_with_filling_fallback(base_request, verbose=verbose)
    if res is None:
        err = mt5.last_error()
        return OrderResult(False, -1, f"order_send returned None: {err}", None, None, None)

    ok = res.retcode in (mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_PLACED)
    return OrderResult(ok, int(res.retcode), str(res.comment), getattr(res, "request_id", None), getattr(res, "order", None), getattr(res, "deal", None))


def close_position(
    symbol: str,
    ticket: int,
    volume: float,
    position_type: int,  # mt5.POSITION_TYPE_BUY ose mt5.POSITION_TYPE_SELL
    deviation: int = 20,
    magic: int = 0,
    comment: str = "",
    verbose: bool = False,
) -> OrderResult:
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        err = mt5.last_error()
        return OrderResult(False, -1, f"symbol_info_tick failed: {err}", None, None, None)

    if position_type == mt5.POSITION_TYPE_BUY:
        close_type = mt5.ORDER_TYPE_SELL
        price = float(tick.bid)
    else:
        close_type = mt5.ORDER_TYPE_BUY
        price = float(tick.ask)

    base_request = {
        "action": mt5.TRADE_ACTION_DEAL,  # [web:64]
        "symbol": symbol,
        "position": int(ticket),  # [web:64]
        "volume": float(volume),
        "type": close_type,
        "price": price,
        "deviation": int(deviation),
        "magic": int(magic),
        "comment": str(comment),
        "type_time": mt5.ORDER_TIME_GTC,
    }

    res = _order_send_with_filling_fallback(base_request, verbose=verbose)
    if res is None:
        err = mt5.last_error()
        return OrderResult(False, -1, f"order_send returned None: {err}", None, None, None)

    ok = res.retcode == mt5.TRADE_RETCODE_DONE
    return OrderResult(ok, int(res.retcode), str(res.comment), getattr(res, "request_id", None), getattr(res, "order", None), getattr(res, "deal", None))


def get_open_positions(symbol: Optional[str] = None):
    if symbol:
        return mt5.positions_get(symbol=symbol)  # [web:250]
    return mt5.positions_get()  # [web:250]


def close_all_positions(
    symbol: Optional[str] = None,
    deviation: int = 20,
    magic: int = 0,
    comment: str = "daily_guard_close_all",
    verbose: bool = False,
) -> list[OrderResult]:
    """
    Mbyll të gjitha pozicionet (opsionalisht vetëm për një symbol).
    Përdoret kur daily stop godet ose për emergency shutdown. [web:250]
    """
    positions = get_open_positions(symbol=symbol)
    if positions is None or len(positions) == 0:
        return []

    results: list[OrderResult] = []

    for p in positions:
        res = close_position(
            symbol=p.symbol,
            ticket=p.ticket,
            volume=p.volume,
            position_type=p.type,
            deviation=deviation,
            magic=magic,
            comment=comment,
            verbose=verbose,
        )
        results.append(res)

    return results
