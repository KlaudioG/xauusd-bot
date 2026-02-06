"""
src/config.py

Ky modul ngarkon konfigurimin nga YAML dhe e kthen në dataclass-e të tipizuara.
Qëllimi kryesor:
1) Të shmangim hardcode në kodin e ekzekutimit.
2) Të kemi strukturë të qartë dhe të validuar për parametrat e bot-it.
3) Të bëjmë kodin më të testueshëm dhe më të mirëmbajtshëm.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class BotConfig:
    symbol: str
    poll_seconds: int
    magic: int
    deviation: int


@dataclass(frozen=True)
class SessionConfig:
    trading_windows: list[tuple[time, time]]


@dataclass(frozen=True)
class RiskConfig:
    daily_loss_limit_usd: float
    max_open_positions: int
    max_trades_per_day: int
    cooldown_minutes_after_trade: int

    risk_per_trade_pct: float
    min_lot: float
    max_lot: float
    lot_step: float

    atr_period: int
    sl_atr_multiplier: float
    tp_rr_ratio: float

    max_spread_points: int
    min_atr_points: int


@dataclass(frozen=True)
class StrategyTrendConfig:
    fast_ema: int
    slow_ema: int
    higher_tf_fast_ema: int
    higher_tf_slow_ema: int


@dataclass(frozen=True)
class StrategyMomentumConfig:
    rsi_period: int
    rsi_long_min: float
    rsi_short_max: float


@dataclass(frozen=True)
class StrategyBreakoutConfig:
    lookback: int


@dataclass(frozen=True)
class StrategyConfig:
    trend: StrategyTrendConfig
    momentum: StrategyMomentumConfig
    breakout: StrategyBreakoutConfig


@dataclass(frozen=True)
class LoggingConfig:
    file: str


@dataclass(frozen=True)
class Settings:
    bot: BotConfig
    session: SessionConfig
    risk: RiskConfig
    strategy: StrategyConfig
    logging: LoggingConfig


def _parse_time(hhmm: str) -> time:
    hour, minute = hhmm.split(":")
    return time(hour=int(hour), minute=int(minute))


def _get(d: dict[str, Any], key: str) -> dict[str, Any]:
    value = d.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"Expected dict for key '{key}', got {type(value)}")
    return value


def load_settings(config_path: str | Path) -> Settings:
    path = Path(config_path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Top-level YAML must be a dictionary")

    bot = _get(raw, "bot")
    session = _get(raw, "session")
    risk = _get(raw, "risk")
    strategy = _get(raw, "strategy")
    logging = _get(raw, "logging")

    windows_raw = session.get("trading_windows", [])
    windows: list[tuple[time, time]] = []
    for item in windows_raw:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError(f"Invalid trading window: {item}")
        windows.append((_parse_time(item[0]), _parse_time(item[1])))

    trend = _get(strategy, "trend")
    momentum = _get(strategy, "momentum")
    breakout = _get(strategy, "breakout")

    return Settings(
        bot=BotConfig(
            symbol=str(bot["symbol"]),
            poll_seconds=int(bot["poll_seconds"]),
            magic=int(bot["magic"]),
            deviation=int(bot["deviation"]),
        ),
        session=SessionConfig(trading_windows=windows),
        risk=RiskConfig(
            daily_loss_limit_usd=float(risk["daily_loss_limit_usd"]),
            max_open_positions=int(risk["max_open_positions"]),
            max_trades_per_day=int(risk["max_trades_per_day"]),
            cooldown_minutes_after_trade=int(
                risk["cooldown_minutes_after_trade"]),
            risk_per_trade_pct=float(risk["risk_per_trade_pct"]),
            min_lot=float(risk["min_lot"]),
            max_lot=float(risk["max_lot"]),
            lot_step=float(risk["lot_step"]),
            atr_period=int(risk["atr_period"]),
            sl_atr_multiplier=float(risk["sl_atr_multiplier"]),
            tp_rr_ratio=float(risk["tp_rr_ratio"]),
            max_spread_points=int(risk["max_spread_points"]),
            min_atr_points=int(risk["min_atr_points"]),
        ),
        strategy=StrategyConfig(
            trend=StrategyTrendConfig(
                fast_ema=int(trend["fast_ema"]),
                slow_ema=int(trend["slow_ema"]),
                higher_tf_fast_ema=int(trend["higher_tf_fast_ema"]),
                higher_tf_slow_ema=int(trend["higher_tf_slow_ema"]),
            ),
            momentum=StrategyMomentumConfig(
                rsi_period=int(momentum["rsi_period"]),
                rsi_long_min=float(momentum["rsi_long_min"]),
                rsi_short_max=float(momentum["rsi_short_max"]),
            ),
            breakout=StrategyBreakoutConfig(
                lookback=int(breakout["lookback"]),
            ),
        ),
        logging=LoggingConfig(file=str(logging["file"])),
    )
