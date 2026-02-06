import MetaTrader5 as mt5

SYMBOL = "XAUUSD"

if not mt5.initialize():
    raise SystemExit(f"init failed: {mt5.last_error()}")

mt5.symbol_select(SYMBOL, True)

info = mt5.symbol_info(SYMBOL)  # [web:249]
print("symbol:", SYMBOL)
# kjo vlerë zakonisht tregon policy default të brokerit
print("filling_mode:", info.filling_mode)
print("trade_mode:", info.trade_mode)
print("volume_min:", info.volume_min, "volume_step:", info.volume_step)

mt5.shutdown()
