"""
00_check_mt5_connection.py

Qëllimi:
1) Të lidhemi me MT5 nga Python (pa e marrë me mend path-in).
2) Të shfaqim info bazë që të dimë:
   - A jemi lidhur realisht?
   - A është trading i lejuar?
   - Çfarë account është (demo/live)?
3) Të mbyllim lidhjen korrekt.

API:
- initialize(): hap lidhjen (mund të hapë edhe terminalin). [web:132]
- last_error(): jep arsyen kur diçka dështon. [web:151]
- terminal_info(): status i terminalit. [web:208]
- account_info(): info e account-it. [web:209]
- shutdown(): mbyll lidhjen. [web:187]
"""

from __future__ import annotations

import os
from dotenv import load_dotenv
import MetaTrader5 as mt5

load_dotenv()


def _init() -> bool:
    """
    1) Provojmë initialize() pa parametra (auto-find).
    2) Nëse dështon, provojmë initialize(path=MT5_PATH) nëse është vendosur në .env. [web:132]
    """
    if mt5.initialize():  # [web:132]
        return True

    # Nëse auto dështoi, provojmë me path manual
    path = os.getenv("MT5_PATH", "").strip()
    if path:
        return mt5.initialize(path=path)  # [web:132]

    return False


def main() -> int:
    ok = _init()
    if not ok:
        print("FAILED to initialize MT5:", mt5.last_error())  # [web:151]
        print("\nFix tips:")
        print("- Lëre MT5 të hapur dhe logged-in.")
        print("- Nëse ke portable ose disa terminale, vendos MT5_PATH te .env, p.sh.:")
        print(r"  MT5_PATH=C:\Program Files\MetaTrader 5\terminal64.exe")
        return 1

    term = mt5.terminal_info()  # [web:208]
    acc = mt5.account_info()    # [web:209]

    print("CONNECTED ✅")
    print("terminal_name:", getattr(term, "name", None))
    print("trade_allowed:", getattr(term, "trade_allowed", None))
    print("account_login:", getattr(acc, "login", None))
    print("account_server:", getattr(acc, "server", None))
    print("account_trade_mode:", getattr(acc, "trade_mode", None))
    print("balance:", getattr(acc, "balance", None))
    print("equity:", getattr(acc, "equity", None))

    mt5.shutdown()  # [web:187]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
