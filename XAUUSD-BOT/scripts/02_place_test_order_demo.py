from __future__ import annotations

import time
import MetaTrader5 as mt5

SYMBOL = "XAUUSD"
MAGIC = 260206
DEVIATION = 20

# Te ty funksionoi filling=0 (FOK), prandaj e vendosim default.
# Fallback e lëmë për siguri. [file:293][web:268]
FILLING_CANDIDATES = [
    mt5.ORDER_FILLING_FOK,     # 0
    mt5.ORDER_FILLING_IOC,     # 1
    mt5.ORDER_FILLING_RETURN,  # 2
    mt5.ORDER_FILLING_BOC,     # 3
]


def connect() -> None:
    # Hap lidhjen me terminalin MT5. [web:132]
    if not mt5.initialize():
        raise RuntimeError(
            f"mt5.initialize() FAILED: {mt5.last_error()}")  # [web:132]


def ensure_symbol(symbol: str) -> None:
    # Aktivizon simbolin në Market Watch. [web:194]
    if not mt5.symbol_select(symbol, True):
        raise RuntimeError(
            f"symbol_select({symbol}) FAILED: {mt5.last_error()}")  # [web:194]


def get_min_volume(symbol: str) -> tuple[float, float]:
    # Merr min lot dhe step (mos i hamendëso). [web:249]
    info = mt5.symbol_info(symbol)  # [web:249]
    if info is None:
        raise RuntimeError(
            f"symbol_info({symbol}) FAILED: {mt5.last_error()}")  # [web:249]
    return float(info.volume_min), float(info.volume_step)


def round_to_step(volume: float, step: float) -> float:
    # Rrumbullakos volumin sipas step-it të brokerit.
    if step <= 0:
        return volume
    return round(volume / step) * step


def order_send_with_filling_fallback(base_request: dict) -> object:
    """
    Pse: brokeri mund të refuzojë filling mode dhe të kthejë 10030.
    Ne provojmë disa ORDER_FILLING_* derisa të marrim DONE/PLACED. [web:268]
    """
    last = None
    for fm in FILLING_CANDIDATES:
        req = dict(base_request)
        req["type_filling"] = fm
        res = mt5.order_send(req)  # [web:64]
        last = res
        if res is None:
            print(
                f"order_send filling={fm} -> None (last_error={mt5.last_error()})")
            continue
        print(
            f"order_send filling={fm} -> retcode={res.retcode} comment={res.comment}")
        if res.retcode in (mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_PLACED):
            return res
    return last


def place_buy(symbol: str, volume: float):
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        raise RuntimeError(
            f"symbol_info_tick({symbol}) FAILED: {mt5.last_error()}")

    sinfo = mt5.symbol_info(symbol)  # [web:249]
    if sinfo is None:
        raise RuntimeError(
            f"symbol_info({symbol}) FAILED: {mt5.last_error()}")  # [web:249]

    point = float(sinfo.point)
    price = float(tick.ask)  # BUY në ask

    sl = price - 200 * point
    tp = price + 200 * point

    base_request = {
        "action": mt5.TRADE_ACTION_DEAL,  # market order [web:64]
        "symbol": symbol,
        "volume": volume,
        "type": mt5.ORDER_TYPE_BUY,
        "price": price,
        "sl": sl,
        "tp": tp,
        "deviation": DEVIATION,
        "magic": MAGIC,
        "comment": "xauusd-bot demo test",
        "type_time": mt5.ORDER_TIME_GTC,
    }

    result = order_send_with_filling_fallback(base_request)
    if result is None:
        raise RuntimeError(
            # [web:64]
            f"BUY order_send returned None. last_error={mt5.last_error()}")
    if result.retcode not in (mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_PLACED):
        raise RuntimeError(
            f"BUY failed. retcode={result.retcode} comment={result.comment}")

    print("BUY SUCCESS:", result)
    return result


def close_first_position(symbol: str):
    # Merr pozicionet e hapura për simbolin. [web:250]
    positions = mt5.positions_get(symbol=symbol)  # [web:250]
    if positions is None:
        raise RuntimeError(
            f"positions_get failed: {mt5.last_error()}")  # [web:250]
    if len(positions) == 0:
        raise RuntimeError("No open positions to close.")

    pos = positions[0]
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        raise RuntimeError(
            f"symbol_info_tick({symbol}) FAILED: {mt5.last_error()}")

    # Për të mbyllur BUY duhet SELL në bid; për të mbyllur SELL duhet BUY në ask.
    close_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_BUY
    close_price = float(
        tick.bid) if close_type == mt5.ORDER_TYPE_SELL else float(tick.ask)

    base_request = {
        "action": mt5.TRADE_ACTION_DEAL,  # [web:64]
        "symbol": symbol,
        # ticket i pozicionit (për identifikim të qartë në mbyllje). [web:64]
        "position": pos.ticket,
        "volume": float(pos.volume),
        "type": close_type,
        "price": close_price,
        "deviation": DEVIATION,
        "magic": MAGIC,
        "comment": "xauusd-bot close demo test",
        "type_time": mt5.ORDER_TIME_GTC,
    }

    result = order_send_with_filling_fallback(base_request)
    if result is None:
        raise RuntimeError(
            # [web:64]
            f"CLOSE order_send returned None. last_error={mt5.last_error()}")
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        raise RuntimeError(
            f"CLOSE failed. retcode={result.retcode} comment={result.comment}")

    print("CLOSE SUCCESS:", result)
    return result


def main() -> int:
    try:
        connect()
        ensure_symbol(SYMBOL)

        vmin, vstep = get_min_volume(SYMBOL)
        volume = round_to_step(vmin, vstep)

        print(f"Using volume={volume} (min={vmin}, step={vstep})")

        place_buy(SYMBOL, volume)

        print("Waiting 10 seconds before closing...")
        time.sleep(10)

        close_first_position(SYMBOL)
        return 0

    except Exception as e:
        print("ERROR:", e)
        return 1

    finally:
        mt5.shutdown()  # [web:187]


if __name__ == "__main__":
    raise SystemExit(main())
