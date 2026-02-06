"""
infra/mt5_compat.py

Compatibility layer për import të MetaTrader5.
Nëse paketa nuk është e instaluar (p.sh. në CI),
modulet importohen prapë për testim të logjikës pure.
"""

from __future__ import annotations


class _MT5Stub:
    ORDER_FILLING_FOK = 0
    ORDER_FILLING_IOC = 1
    ORDER_FILLING_RETURN = 2
    ORDER_FILLING_BOC = 3

    ORDER_TYPE_BUY = 0
    ORDER_TYPE_SELL = 1
    ORDER_TIME_GTC = 0
    TRADE_ACTION_DEAL = 0

    TRADE_RETCODE_DONE = 10009
    TRADE_RETCODE_PLACED = 10008

    POSITION_TYPE_BUY = 0

    TIMEFRAME_M1 = 1
    TIMEFRAME_M5 = 5
    TIMEFRAME_M15 = 15

    def __getattr__(self, name):
        def _missing(*args, **kwargs):
            raise RuntimeError(
                f"MetaTrader5 package is not available; attempted to use '{name}'"
            )

        return _missing


try:
    import MetaTrader5 as mt5  # type: ignore
except Exception:  # pragma: no cover
    mt5 = _MT5Stub()  # type: ignore
