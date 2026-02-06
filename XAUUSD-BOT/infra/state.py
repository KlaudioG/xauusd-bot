"""
infra/state.py

State i thjeshtë runtime për procesin aktual të bot-it.
Kjo ndihmon për rregulla si cooldown pa u varur vetëm nga CSV.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class RuntimeState:
    last_trade_at: datetime | None = None
