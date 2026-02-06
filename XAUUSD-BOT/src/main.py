"""
src/main.py

Niset me:
- python .\\src\\main.py

Ky projekt mban paketat strategy/, risk/, mt5/ në ROOT.
Kur nisim një script nga /src, Python mund të mos i gjejë ato foldera.
Prandaj, në start shtojmë project root në sys.path. [web:364]
Ky është entrypoint-i kryesor i bot-it.
Arkitektura e rrjedhës:
1) Inicializo MT5 dhe konfigurimin.
2) Në çdo iterim kontrollo risk guardrails.
3) Gjenero sinjal vetëm nëse kushtet e riskut e lejojnë.
4) Llogarit SL/TP me ATR dhe lot size me risk-based sizing.
5) Ekzekuto order dhe log-o çdo vendim në CSV.

Objektivi i këtij dizajni:
- Transparencë e plotë në vendime (audit trail),
- Izolim i përgjegjësive (strategy/risk/execution/config),
- Parametrizim pa prekur kodin.
"""

from __future__ import annotations
from src.config import Settings, load_settings
from risk.sizing import calculate_risk_based_lot
from risk.risk_engine import can_trade_now
from mt5.execution import close_all_positions, get_open_positions, place_market_order
from infra.state import RuntimeState
from infra.mt5_compat import mt5
from mt5.execution import place_market_order, get_open_positions, close_all_positions
from risk.daily_guard import check_daily_loss_limit
from strategy.signals import generate_signal
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime, time as dtime
import time

import sys
import time
from datetime import datetime, time as dtime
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
# Sigurojmë që paketat e projektit të jenë të importueshme edhe kur nisim nga /src.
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
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.yaml"


def in_trading_window(now: datetime) -> bool:


def in_trading_window(now: datetime, windows: list[tuple[dtime, dtime]]) -> bool:
    """Lejon trading vetëm në sesionet e përcaktuara."""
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
    return any(start <= t <= end for start, end in windows)


def ensure_connected_and_symbol(symbol: str) -> None:
    """Inicializon terminalin MT5 dhe siguron që simboli është i selektuar."""
    if not mt5.initialize():
        raise RuntimeError(f"mt5.initialize failed: {mt5.last_error()}")

    if not mt5.symbol_select(symbol, True):
        raise RuntimeError(f"symbol_select failed: {mt5.last_error()}")


def append_log(row: dict) -> None:


def append_log(log_path: Path, row: dict) -> None:
    """Append në CSV pa humbur historikun e mëparshëm."""
    log_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.DataFrame([row])
    if not LOG_PATH.exists():
        df.to_csv(LOG_PATH, index=False)
    if not log_path.exists():
        df.to_csv(log_path, index=False)
    else:
        df.to_csv(LOG_PATH, mode="a", header=False, index=False)
        df.to_csv(log_path, mode="a", header=False, index=False)


def count_trades_today_from_log(now: datetime) -> int:
    if not LOG_PATH.exists():


def count_trades_today_from_log(log_path: Path, now: datetime) -> int:
    """Numëron sa trade reale (TRADE_SENT me ok=True) janë bërë sot."""
    if not log_path.exists():
        return 0

    df = pd.read_csv(LOG_PATH)
    if df.empty or "ts" not in df.columns:
    df = pd.read_csv(log_path)
    if df.empty or "ts" not in df.columns or "action" not in df.columns:
        return 0

    today = now.date().isoformat()
    df_today = df[df["ts"].astype(str).str.startswith(today)]
    if "action" not in df_today.columns:
        return 0
    today_df = df[df["ts"].astype(str).str.startswith(today)]
    if "ok" in today_df.columns:
        return int(((today_df["action"] == "TRADE_SENT") & (today_df["ok"] == True)).sum())
    return int((today_df["action"] == "TRADE_SENT").sum())

    return int((df_today["action"] == "TRADE_SENT").sum())


def _build_sl_tp(signal_side: str, entry: float, atr_points: float, point: float, sl_mult: float, rr: float) -> tuple[float, float]:
    """Build dynamic SL/TP from ATR with minimum 20 points stop."""
    stop_points = max(atr_points * sl_mult, 20.0)
    tp_points = stop_points * rr

    if signal_side == "buy":
        sl = entry - stop_points * point
        tp = entry + tp_points * point
    else:
        sl = entry + stop_points * point
        tp = entry - tp_points * point

    return float(sl), float(tp)


def main():
    ensure_connected_and_symbol(SYMBOL)


def run(settings: Settings) -> None:
    symbol = settings.bot.symbol
    log_path_cfg = (settings.logging.file or "").strip()
    log_path = PROJECT_ROOT / log_path_cfg if log_path_cfg else LOG_PATH

    ensure_connected_and_symbol(symbol)
    state = RuntimeState()
    daily_locked = False

    try:
        while True:
            now = datetime.now()

            # Daily guard + HARD LOCK close-all
            status = check_daily_loss_limit(DAILY_LOSS_LIMIT_USD, now=now)
            if not status.allowed:
            # 1) HARD daily guard.
            daily_status = check_daily_loss_limit(
                settings.risk.daily_loss_limit_usd, now=now)
            if not daily_status.allowed:
                if not daily_locked:
                    # Në momentin e goditjes së limitit: mbyll të gjitha pozicionet.
                    results = close_all_positions(
                        symbol=SYMBOL,
                        deviation=DEVIATION,
                        magic=MAGIC,
                        symbol=symbol,
                        deviation=settings.bot.deviation,
                        magic=settings.bot.magic,
                        comment="daily_guard_close_all",
                        verbose=False,
                    )
                    append_log({
                    append_log(log_path, {
                        "ts": now.isoformat(timespec="seconds"),
                        "symbol": SYMBOL,
                        "symbol": symbol,
                        "action": "DAILY_LOCK_CLOSE_ALL",
                        "reason": status.reason,
                        "realized_pnl": status.realized_pnl,
                        "reason": daily_status.reason,
                        "realized_pnl": daily_status.realized_pnl,
                        "closed_count": len(results),
                        "close_results_ok": int(sum(1 for r in results if r.ok)),
                    })
                    daily_locked= True

                append_log({
                append_log(log_path, {
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "symbol": symbol,
                    "action": "DISABLED",
                    "reason": status.reason,
                    "realized_pnl": status.realized_pnl,
                    "reason": daily_status.reason,
                    "realized_pnl": daily_status.realized_pnl,
                })
                time.sleep(5)
                time.sleep(settings.bot.poll_seconds)
                continue

            daily_locked= False

            # Trading window
            if not in_trading_window(now):
                append_log({
            # 2) Session filter.
            if not in_trading_window(now, settings.session.trading_windows):
                append_log(log_path, {
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "symbol": symbol,
                    "action": "SKIP",
                    "reason": "Outside trading window",
                    "reason": "outside trading window",
                })
                time.sleep(1)
                time.sleep(settings.bot.poll_seconds)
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
            positions= get_open_positions(symbol=SYMBOL)
            # 3) Risk engine për limits + cooldown.
            positions= get_open_positions(symbol=symbol)
            open_count= 0 if positions is None else len(positions)
            if open_count >= MAX_OPEN_POSITIONS:
                append_log({
            trades_today= count_trades_today_from_log(log_path, now)

            decision= can_trade_now(
                now=now,
                open_positions_count=open_count,
                trades_today=trades_today,
                max_open_positions=settings.risk.max_open_positions,
                max_trades_per_day=settings.risk.max_trades_per_day,
                last_trade_at=state.last_trade_at,
                cooldown_minutes=settings.risk.cooldown_minutes_after_trade,
            )
            if not decision.allowed:
                append_log(log_path, {
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "symbol": symbol,
                    "action": "SKIP",
                    "reason": f"Max open positions reached: {open_count}",
                    "reason": decision.reason,
                    "open_count": open_count,
                    "trades_today": trades_today,
                })
                time.sleep(1)
                time.sleep(settings.bot.poll_seconds)
                continue

            # Signal
            sig= generate_signal(SYMBOL)
            # 4) Signal generation (multi-filter).
            sig= generate_signal(symbol, settings)
            if sig is None:
                append_log({
                append_log(log_path, {
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": SYMBOL,
                    "symbol": symbol,
                    "action": "NO_SIGNAL",
                    "reason": "No valid signal",
                    "reason": "filters not aligned",
                })
                time.sleep(1)
                time.sleep(settings.bot.poll_seconds)
                continue

            # SL/TP fixed
            point, tick= get_point_and_tick(SYMBOL)
            # 5) Merr tick + point për entry dhe distanca çmimi.
            sinfo= mt5.symbol_info(symbol)
            tick= mt5.symbol_info_tick(symbol)
            if sinfo is None or tick is None:
                append_log(log_path, {
                    "ts": now.isoformat(timespec="seconds"),
                    "symbol": symbol,
                    "action": "ERROR",
                    "reason": f"symbol/tick unavailable: {mt5.last_error()}",
                })
                time.sleep(settings.bot.poll_seconds)
                continue

            if sig.side == "buy":
                entry= float(tick.ask)
                sl= entry - SL_POINTS * point
                tp= entry + TP_POINTS * point
            else:
                entry= float(tick.bid)
                sl= entry + SL_POINTS * point
                tp= entry - TP_POINTS * point
            point= float(sinfo.point)
            entry= float(tick.ask) if sig.side == "buy" else float(tick.bid)

            # 6) Dynamic SL/TP sipas ATR.
            sl, tp= _build_sl_tp(
                signal_side=sig.side,
                entry=entry,
                atr_points=sig.atr_points,
                point=point,
                sl_mult=settings.risk.sl_atr_multiplier,
                rr=settings.risk.tp_rr_ratio,
            )

            volume= 0.01
            # 7) Risk-based sizing sipas equity + stop distance.
            acc= mt5.account_info()
            equity= float(acc.equity) if acc is not None else 1000.0
            volume= calculate_risk_based_lot(
                symbol=symbol,
                equity=equity,
                risk_pct=settings.risk.risk_per_trade_pct,
                entry_price=entry,
                stop_price=sl,
                min_lot=settings.risk.min_lot,
                max_lot=settings.risk.max_lot,
                lot_step=settings.risk.lot_step,
            )

            # 8) Ekzekutim order.
            res= place_market_order(
                symbol=SYMBOL,
                symbol=symbol,
                side=sig.side,
                volume=volume,
                sl=sl,
                tp=tp,
                deviation=DEVIATION,
                magic=MAGIC,
                comment=f"mvp {sig.reason}",
                deviation=settings.bot.deviation,
                magic=settings.bot.magic,
                comment=f"alpha {sig.reason}",
                verbose=False,
            )

            append_log({
            append_log(log_path, {
                "ts": now.isoformat(timespec="seconds"),
                "symbol": SYMBOL,
                "symbol": symbol,
                "action": "TRADE_SENT",
                "side": sig.side,
                "entry": entry,
                "volume": volume,
                "sl": sl,
                "tp": tp,
                "ok": res.ok,
                "retcode": res.retcode,
                "comment": res.comment,
                "atr_points": sig.atr_points,
                "spread_points": sig.spread_points,
                "reason": sig.reason,
                "ok": bool(res.ok),
                "retcode": int(res.retcode),
                "comment": str(res.comment),
            })

            time.sleep(3)
            if res.ok:
                state.last_trade_at= now

            time.sleep(settings.bot.poll_seconds)

    finally:
        mt5.shutdown()


def main() -> None:
    settings= load_settings(SETTINGS_PATH)
    run(settings)


if __name__ == "__main__":
    main()
