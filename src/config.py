"""
src/config.py

Qëllimi:
- Centralizim i të gjitha konfiguracioneve të botit.
- Lexim nga environment variables, YAML, ose defaults.
"""

from datetime import time as dtime
from pathlib import Path
from typing import Optional
import os
import yaml


class Config:
    """Konfigurata kryesore e botit."""

    # MT5 Settings
    SYMBOL: str = "XAUUSD"
    ACCOUNT_TYPE: str = os.getenv(
        "MT5_ACCOUNT_TYPE", "demo")  # 'demo' ose 'real'

    # Trading Parameters
    DAILY_LOSS_LIMIT_USD: float = 50.0
    MAX_OPEN_POSITIONS: int = 1
    MAX_TRADES_PER_DAY: int = 10
    DEFAULT_VOLUME: float = 0.01  # lot size

    # SL/TP Parameters (në points)
    SL_POINTS: int = 200
    TP_POINTS: int = 300

    # Order Execution
    DEVIATION: int = 20
    MAGIC: int = 260206
    COMMENT_PREFIX: str = "mvp"

    # Trading Windows (EET = Europe/Athens)
    TRADING_WINDOWS: list = [
        (dtime(10, 0), dtime(13, 0)),
        (dtime(15, 0), dtime(18, 0)),
    ]

    # Path Settings
    PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]
    LOG_DIR: Path = PROJECT_ROOT / "data" / "logs"
    DATA_DIR: Path = PROJECT_ROOT / "data"
    RAW_DATA_DIR: Path = DATA_DIR / "raw"
    REPORTS_DIR: Path = DATA_DIR / "reports"

    # Log Files
    LOG_PATH: Path = LOG_DIR / "bot_decisions.csv"
    REPORT_PATH: Path = REPORTS_DIR / "daily_report.txt"

    # Strategy Parameters
    TREND_FAST_EMA: int = 20
    TREND_SLOW_EMA: int = 50
    BREAKOUT_LOOKBACK: int = 10
    MAX_SPREAD_POINTS: int = 10

    # Indicator Parameters
    RSI_PERIOD: int = 14
    RSI_OVERBOUGHT: int = 70
    RSI_OVERSOLD: int = 30

    @classmethod
    def init_directories(cls) -> None:
        """Krijo të gjithë direktoriumet e nevojshëm."""
        cls.LOG_DIR.mkdir(parents=True, exist_ok=True)
        cls.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        cls.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def load_from_yaml(cls, yaml_path: Path) -> None:
        """Ngarko konfiguracionet nga YAML file."""
        if yaml_path.exists():
            with open(yaml_path, 'r') as f:
                config_dict = yaml.safe_load(f) or {}
                for key, value in config_dict.items():
                    if hasattr(cls, key):
                        setattr(cls, key, value)

    @classmethod
    def to_dict(cls) -> dict:
        """Ktheq të gjithë konfiguracionet si dictionary."""
        return {
            key: getattr(cls, key)
            for key in dir(cls)
            if not key.startswith('_') and key.isupper()
        }


# Initialize
Config.init_directories()
