"""
01_dump_rates_csv.py

Qëllimi (pse ekziston ky script):
- Të provojmë që Python po merr data reale nga MT5 për XAUUSD në TIMEFRAME 1m dhe 5m.
- T'i ruajmë ato në CSV (data/raw/) që t'i inspektojmë (timestamps, spread, prices).
- Ky është “gate” përpara strategjisë: nëse data s'janë OK, çdo gjë tjetër bie poshtë.

API që përdorim:
- mt5.initialize(): hap lidhjen me terminalin MT5. [web:132]
- mt5.symbol_select(): siguron që simboli është në Market Watch. [web:194]
- mt5.copy_rates_from_pos(): merr bars duke filluar nga bar-i 0 (i fundit) drejt së shkuarës. [web:124]
- mt5.shutdown(): mbyll lidhjen me terminalin. [web:187]
"""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import MetaTrader5 as mt5

SYMBOL = "XAUUSD"
BARS = 500  # Sa candle do dump-ojmë
OUT_DIR = Path("data/raw")


def _ensure_dirs() -> None:
    # Krijojmë folderin ku do ruajmë CSV-të, nëse s'ekziston.
    OUT_DIR.mkdir(parents=True, exist_ok=True)


def _connect_mt5() -> None:
    # Lidhu me MT5 terminalin.
    # Nëse dështon, last_error() na tregon arsyen. [web:132][web:124]
    if not mt5.initialize():
        raise RuntimeError(
            f"mt5.initialize() FAILED: {mt5.last_error()}")  # [web:132]


def _ensure_symbol(symbol: str) -> None:
    # E vendos simbolin në Market Watch (enable=True). [web:194]
    # Pa këtë, disa brokera nuk të japin data/trading për simbolin.
    if not mt5.symbol_select(symbol, True):
        raise RuntimeError(
            f"symbol_select({symbol}) FAILED: {mt5.last_error()}")  # [web:194]


def _fetch_rates(symbol: str, timeframe: int, count: int) -> pd.DataFrame:
    # copy_rates_from_pos kthen numpy array me kolonat:
    # time, open, high, low, close, tick_volume, spread, real_volume. [web:124]
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)  # [web:124]
    if rates is None:
        raise RuntimeError(
            # [web:124]
            f"copy_rates_from_pos returned None. last_error={mt5.last_error()}")

    df = pd.DataFrame(rates)

    # time vjen si UNIX timestamp (sekonda). E kthejmë në datetime për lexim. [web:124]
    df["time"] = pd.to_datetime(df["time"], unit="s")

    return df


def main() -> int:
    _ensure_dirs()

    try:
        _connect_mt5()
        _ensure_symbol(SYMBOL)

        df_m1 = _fetch_rates(SYMBOL, mt5.TIMEFRAME_M1, BARS)
        df_m5 = _fetch_rates(SYMBOL, mt5.TIMEFRAME_M5, BARS)

        m1_path = OUT_DIR / "xauusd_m1.csv"
        m5_path = OUT_DIR / "xauusd_m5.csv"

        df_m1.to_csv(m1_path, index=False)
        df_m5.to_csv(m5_path, index=False)

        print(f"Saved: {m1_path}")
        print(f"Saved: {m5_path}")

        # Quick sanity prints
        print("\nM1 last 3 rows:")
        print(df_m1.tail(3).to_string(index=False))

        print("\nM5 last 3 rows:")
        print(df_m5.tail(3).to_string(index=False))

        return 0

    except Exception as e:
        print("ERROR:", e)
        return 1

    finally:
        # Mbyll lidhjen gjithmonë, edhe nëse ka error. [web:187]
        mt5.shutdown()  # [web:187]


if __name__ == "__main__":
    raise SystemExit(main())
