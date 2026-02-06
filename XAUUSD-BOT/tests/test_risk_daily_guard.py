from datetime import datetime, timedelta

from risk.risk_engine import can_trade_now


def test_can_trade_now_cooldown_blocks():
    now = datetime(2026, 1, 1, 10, 0)
    last_trade = now - timedelta(minutes=2)

    decision = can_trade_now(
        now=now,
        open_positions_count=0,
        trades_today=1,
        max_open_positions=1,
        max_trades_per_day=8,
        last_trade_at=last_trade,
        cooldown_minutes=5,
    )

    assert not decision.allowed
    assert "cooldown" in decision.reason


def test_can_trade_now_allows_when_limits_ok():
    now = datetime(2026, 1, 1, 10, 0)
    decision = can_trade_now(
        now=now,
        open_positions_count=0,
        trades_today=1,
        max_open_positions=1,
        max_trades_per_day=8,
        last_trade_at=None,
        cooldown_minutes=5,
    )

    assert decision.allowed
