"""
mt5/connector.py

Qëllimi:
- Menaxhim i lidhjes me MetaTrader 5.
- Initialize/shutdown, symbol selection, account info.
"""

from __future__ import annotations

from typing import Optional
import MetaTrader5 as mt5

from src.config import Config


class MT5Connector:
    """Menaxhon lidhjen me MT5."""

    _initialized: bool = False

    @classmethod
    def initialize(cls) -> bool:
        """Inicializon MT5 lidhjen."""
        if cls._initialized:
            return True

        if not mt5.initialize():
            print(f"MT5 initialize failed: {mt5.last_error()}")
            return False

        cls._initialized = True
        print("✓ MT5 initialized successfully")
        return True

    @classmethod
    def select_symbol(cls, symbol: str) -> bool:
        """Zgjidh një symbol për tregtim."""
        if not cls._initialized:
            if not cls.initialize():
                return False

        if not mt5.symbol_select(symbol, True):
            print(f"symbol_select({symbol}) failed: {mt5.last_error()}")
            return False

        print(f"✓ Symbol {symbol} selected")
        return True

    @classmethod
    def shutdown(cls) -> None:
        """Mbyll lidhjen me MT5."""
        if cls._initialized:
            mt5.shutdown()
            cls._initialized = False
            print("✓ MT5 shutdown")

    @classmethod
    def get_account_info(cls) -> Optional[dict]:
        """Merr informacionin e llogarisë."""
        if not cls._initialized:
            return None

        info = mt5.account_info()
        if info is None:
            print(f"account_info failed: {mt5.last_error()}")
            return None

        return {
            "login": info.login,
            "server": info.server,
            "currency": info.currency,
            "balance": info.balance,
            "equity": info.equity,
            "profit": info.profit,
            "margin": info.margin,
            "margin_free": info.margin_free,
        }

    @classmethod
    def get_symbol_info(cls, symbol: str) -> Optional[dict]:
        """Merr informacionin e simbolit."""
        sinfo = mt5.symbol_info(symbol)
        if sinfo is None:
            print(f"symbol_info({symbol}) failed: {mt5.last_error()}")
            return None

        return {
            "symbol": sinfo.name,
            "point": float(sinfo.point),
            "digits": sinfo.digits,
            "bid": 0.0,
            "ask": 0.0,
        }

    @classmethod
    def is_connected(cls) -> bool:
        """Kontrollo nëse jemi i lidhur."""
        return cls._initialized

    @classmethod
    def login(cls, login: int, password: str, server: str) -> bool:
        """Provoni të login në një account (demo/real).

        Përdorni vetëm kur MT5 terminal është i hapur dhe konfiguruar.
        """
        if not cls._initialized:
            if not cls.initialize():
                return False

        try:
            ok = mt5.login(login, password=password, server=server)
            if not ok:
                print(f"MT5 login failed: {mt5.last_error()}")
                return False
            print(f"✓ Logged in to MT5 account {login} on {server}")
            return True
        except Exception as e:
            print(f"MT5 login exception: {e}")
            return False
