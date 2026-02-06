"""
src/main.py

Niset me:
- python .\\src\\main.py

Ky projekt mban paketat strategy/, risk/, mt5/ në ROOT.
Kur nisim një script nga /src, Python mund të mos i gjejë ato foldera.
Prandaj, në start shtojmë project root në sys.path. [web:364]
"""
from __future__ import annotations
from mt5.execution import place_market_order, get_open_positions, close_all_positions
from risk.daily_guard import check_daily_loss_limit
from strategy.signals import generate_signal
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime, time as dtime
import time

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

print("=== DEBUG IMPORT ===")
print("PROJECT_ROOT =", PROJECT_ROOT)
print("sys.path[0]   =", sys.path[0])
print("dir mt5/ exists?", Path(PROJECT_ROOT / "mt5").exists())
print("dir mt5/__init__.py?", (PROJECT_ROOT / "mt5/__init__.py").exists())
print("dir mt5/execution.py?", (PROJECT_ROOT / "mt5/execution.py").exists())
print("==================")


# 1) SHTO PROJECT ROOT NË sys.path (që të gjenden strategy/, risk/, mt5/ që janë në ROOT)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


SYMBOL = "XAUUSD"

DAILY_LOSS_LIMIT_USD = 50.0
MAX_OPEN_POSITIONS = 1
MAX_TRADES_PER_DAY = 10

SL_POINTS = 200
TP_POINTS = 300

DEVIATION = 20
MAGIC = 260206

TRADING_WINDOWS = [
    (dtime(10, 0), dtime(13, 0)),
    (dtime(15, 0), dtime(18, 0)),
]

LOG_DIR = PROJECT_ROOT / "data" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_PATH = LOG_DIR / "bot_decisions.csv"


def in_trading_window(now: datetime) -> bool:
    t = now.time()
    return any(start <= t <= end for start, end in TRADING_WINDOWS)


def get_point_and_tick(symbol: str):
    sinfo = mt5.symbol_info(symbol)
    if sinfo is None:
        raise RuntimeError(f"symbol_info({symbol}) failed: {mt5.last_error()}")

    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        raise RuntimeError(
            f"symbol_info_tick({symbol}) failed: {mt5.last_error()}")

    return float(sinfo.point), tick


def ensure_connected_and_symbol(symbol: str) -> None:
    if not mt5.initialize():
        raise RuntimeError(f"mt5.initialize failed: {mt5.last_error()}")

    if not mt5.symbol_select(symbol, True):
        raise RuntimeError(f"symbol_select failed: {mt5.last_error()}")


def append_log(row: dict) -> None:
    df = pd.DataFrame([row])
    if not LOG_PATH.exists():
        df.to_csv(LOG_PATH, index=False)
    else:
        df.to_csv(LOG_PATH, mode="a", header=False, index=False)


def count_trades_today_from_log(now: datetime) -> int:
    if not LOG_PATH.exists():
        return 0

    df = pd.read_csv(LOG_PATH)
    if df.empty or "ts" not in df.columns:
        return 0

    today = now.date().isoformat()
    df_today = df[df["ts"].astype(str).str.startswith(today)]
    if "action" not in df_today.columns:
        return 0

    return int((df_today["action"] == "TRADE_SENT").sum())


def main():
    ensure_connected_and_symbol(SYMBOL)

    daily_locked = False

    try:
        while True:
            now = datetime.now()

            # Daily guard + HARD LOCK close-all
            status = check_daily_loss_limit(DAILY_LOSS_LIMIT_USD, now=now)
            if not status.allowed:
                if not daily_locked:
                    results = close_all_positions(
                        symbol=SYMBOL,
                        deviation=DEVIATION,
                        magic=MAGIC,
                        comment="daily_guard_close_all",
                        verbose=False,
                    )
                    append_log({
                        "ts": now.isoformat(timespec="seconds"),
                        "symbol": SYMBOL,
                        "action": "DAILY_LOCK_CLOSE_ALL",
                        "reason": status.reason,
                        "realized_pnl": status.realized_pnl,
                        "closed_count": len(results),
                        "close_results_ok": int(sum(1 for r in results if r.ok)),
                    })
                    daily_locked = True

                append_log({
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "action": "DISABLED",
                    "reason": status.reason,
                    "realized_pnl": status.realized_pnl,
                })
                time.sleep(5)
                continue

            daily_locked = False

            # Trading window
            if not in_trading_window(now):
                append_log({
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "action": "SKIP",
                    "reason": "Outside trading window",
                })
                time.sleep(1)
                continue

            # Max trades/day
            if count_trades_today_from_log(now) >= MAX_TRADES_PER_DAY:
                append_log({
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "action": "SKIP",
                    "reason": "Max trades/day reached",
                })
                time.sleep(5)
                continue

            # Max open positions
            positions = get_open_positions(symbol=SYMBOL)
            open_count = 0 if positions is None else len(positions)
            if open_count >= MAX_OPEN_POSITIONS:
                append_log({
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "action": "SKIP",
                    "reason": f"Max open positions reached: {open_count}",
                })
                time.sleep(1)
                continue

            # Signal
            sig = generate_signal(SYMBOL)
            if sig is None:
                append_log({
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "action": "NO_SIGNAL",
                    "reason": "No valid signal",
                })
                time.sleep(1)
                continue

            # SL/TP fixed
            point, tick = get_point_and_tick(SYMBOL)

            if sig.side == "buy":
                entry = float(tick.ask)
                sl = entry - SL_POINTS * point
                tp = entry + TP_POINTS * point
            else:
                entry = float(tick.bid)
                sl = entry + SL_POINTS * point
                tp = entry - TP_POINTS * point

            volume = 0.01

            res = place_market_order(
                symbol=SYMBOL,
                side=sig.side,
                volume=volume,
                sl=sl,
                tp=tp,
                deviation=DEVIATION,
                magic=MAGIC,
                comment=f"mvp {sig.reason}",
                verbose=False,
            )

            append_log({
                "ts": now.isoformat(timespec="seconds"),
                "symbol": SYMBOL,
                "action": "TRADE_SENT",
                "side": sig.side,
                "volume": volume,
                "sl": sl,
                "tp": tp,
                "ok": res.ok,
                "retcode": res.retcode,
                "comment": res.comment,
                "reason": sig.reason,
            })

            time.sleep(3)

    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
