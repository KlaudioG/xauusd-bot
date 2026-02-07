r"""
src/main.py

AGGRESSIVE SCALPING BOT - XAUUSD
Must be run from XAUUSD-BOT root:
  cd c:\Users\gorka\OneDrive\Desktop\xauusd-bot1\xauusd-bot\XAUUSD-BOT
  python src/main.py
"""
from __future__ import annotations
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime, time as dtime
import time
import os
from pathlib import Path
import sys

# Ensure project root is on sys.path before local package imports
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
# Also include current working directory to be tolerant when running from other folders
try:
    CWD = Path.cwd()
    if str(CWD) not in sys.path:
        sys.path.insert(0, str(CWD))
except Exception:
    pass


# Local modules (after sys.path setup) - import with clearer error if it fails
try:
    from mt5.execution import (
        place_market_order,
        get_open_positions,
        close_all_positions,
    )
    from risk.daily_guard import check_daily_loss_limit
    from strategy.signals import generate_signal
except Exception as e:
    print("Failed to import local packages. sys.path=", sys.path)
    raise


# Standard library

# Third-party

# Local modules (safe after sys.path)


# ============ AGGRESSIVE SCALPING CONFIG ============
SYMBOL = "XAUUSD"
DRY_RUN = False  # When False, send REAL orders to MT5 demo account

# Risk Parameters
DAILY_LOSS_LIMIT_USD = 30.0  # Reduced for scalping
MAX_OPEN_POSITIONS = 2       # Allow 2 concurrent trades
MAX_TRADES_PER_DAY = 50      # Much higher trade frequency
DEFAULT_VOLUME = 0.02        # Higher volume (0.02 lot)

# Aggressive Scalping: Tight SL/TP
SL_POINTS = 80               # Tight stop-loss (was 200)
TP_POINTS = 40               # Quick take-profit (was 300)
# Profile: Win small, lose small, do it OFTEN
# Expected: ~50% win rate, but 1:0.5 risk/reward = profitable if >50%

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
    # Basic initialize
    if not mt5.initialize():
        raise RuntimeError(f"mt5.initialize failed: {mt5.last_error()}")

    # If demo login credentials are provided via env, attempt to login
    mt5_login = os.getenv("MT5_LOGIN")
    mt5_password = os.getenv("MT5_PASSWORD")
    mt5_server = os.getenv("MT5_SERVER")
    if mt5_login and mt5_password and mt5_server:
        try:
            from mt5.connector import MT5Connector

            # mt5_login may be string; cast to int if numeric
            try:
                login_int = int(mt5_login)
            except Exception:
                login_int = mt5_login

            MT5Connector.login(login_int, mt5_password, mt5_server)
        except Exception:
            # non-fatal: continue — we still have initialize()
            print("Warning: demo login attempt failed or MT5Connector not available")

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
    try:
        # be tolerant to malformed lines in log (skip bad lines)
        df = pd.read_csv(LOG_PATH, on_bad_lines='skip', engine='python')
    except Exception:
        return 0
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

            volume = DEFAULT_VOLUME  # From config (0.02 for scalping)

            if DRY_RUN:
                # Simulate market order in dry-run mode (no real order sent)
                from types import SimpleNamespace

                res = SimpleNamespace(ok=True, retcode=0, comment="DRY_RUN")
                append_log({
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "action": "TRADE_SIMULATED",
                    "side": sig.side,
                    "volume": volume,
                    "sl": sl,
                    "tp": tp,
                    "ok": res.ok,
                    "retcode": res.retcode,
                    "comment": res.comment,
                    "reason": sig.reason,
                })
            else:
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
