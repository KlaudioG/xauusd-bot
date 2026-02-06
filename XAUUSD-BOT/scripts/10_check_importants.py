"""Kontroll i shpejtë për importet kryesore të projektit."""

from __future__ import annotations


def main() -> int:
    ok = True

    try:
        import pandas as pd  # noqa: F401
        print("[OK] pandas import")
    except Exception as exc:
        ok = False
        print(f"[FAIL] pandas import: {exc}")

    try:
        import yaml  # noqa: F401
        print("[OK] PyYAML import")
    except Exception as exc:
        ok = False
        print(f"[FAIL] PyYAML import: {exc}")

    try:
        import MetaTrader5 as mt5  # noqa: F401
        print("[OK] MetaTrader5 import")
    except Exception as exc:
        ok = False
        print(f"[WARN] MetaTrader5 import: {exc}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
