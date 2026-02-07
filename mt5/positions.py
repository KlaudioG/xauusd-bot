"""
mt5/positions.py

Qëllimi:
- Menaxhim i pozicioneve: marrja, mbyllja, informacioni.
"""

from __future__ import annotations

from typing import Optional, List
import MetaTrader5 as mt5


class Position:
    """Përfaqëson një pozicion të hapur."""

    def __init__(self, mt5_position):
        self.ticket = int(mt5_position.ticket)
        self.symbol = str(mt5_position.symbol)
        # POSITION_TYPE_BUY ose POSITION_TYPE_SELL
        self.type = int(mt5_position.type)
        self.volume = float(mt5_position.volume)
        self.price_open = float(mt5_position.price_open)
        self.sl = float(mt5_position.sl)
        self.tp = float(mt5_position.tp)
        self.profit = float(mt5_position.profit)
        self.commission = float(mt5_position.commission)
        self.swap = float(mt5_position.swap)
        self.time = int(mt5_position.time)

    @property
    def side(self) -> str:
        """Kthen 'buy' ose 'sell'."""
        return "buy" if self.type == mt5.POSITION_TYPE_BUY else "sell"

    @property
    def total_pnl(self) -> float:
        """Shuma e profit + commission + swap."""
        return self.profit + self.commission + self.swap

    def __repr__(self) -> str:
        return (
            f"Position(ticket={self.ticket}, symbol={self.symbol}, "
            f"side={self.side}, volume={self.volume}, "
            f"pnl={self.total_pnl:.2f})"
        )


class PositionManager:
    """Menaxhon pozicionet."""

    @staticmethod
    def get_open_positions(symbol: Optional[str] = None) -> Optional[List[Position]]:
        """Merr të gjitha pozicionet e hapura (opsionalisht për një symbol)."""
        mt5_positions = mt5.positions_get(
            symbol=symbol) if symbol else mt5.positions_get()

        if mt5_positions is None or len(mt5_positions) == 0:
            return []

        return [Position(p) for p in mt5_positions]

    @staticmethod
    def get_position_count(symbol: Optional[str] = None) -> int:
        """Merr numrin e pozicioneve të hapura."""
        positions = PositionManager.get_open_positions(symbol=symbol)
        return len(positions) if positions else 0

    @staticmethod
    def get_total_profit(symbol: Optional[str] = None) -> float:
        """Merr fitimin/humbjen totale të pozicioneve të hapura."""
        positions = PositionManager.get_open_positions(symbol=symbol)
        if not positions:
            return 0.0

        return sum(p.total_pnl for p in positions)

    @staticmethod
    def position_exists(symbol: str, side: str) -> bool:
        """Kontrollo nëse ka pozicion për këtë symbol dhe side."""
        positions = PositionManager.get_open_positions(symbol=symbol)
        if not positions:
            return False

        target_side = "buy" if side.lower() == "buy" else "sell"
        return any(p.side == target_side for p in positions)

    @staticmethod
    def get_positions_info(symbol: Optional[str] = None) -> List[dict]:
        """Kthen info të pozicioneve si lista dictionaries."""
        positions = PositionManager.get_open_positions(symbol=symbol)
        if not positions:
            return []

        return [
            {
                "ticket": p.ticket,
                "symbol": p.symbol,
                "side": p.side,
                "volume": p.volume,
                "price_open": p.price_open,
                "sl": p.sl,
                "tp": p.tp,
                "profit": p.profit,
                "total_pnl": p.total_pnl,
            }
            for p in positions
        ]
