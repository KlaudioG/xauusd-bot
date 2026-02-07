# XAUUSD-BOT

A small aggressive scalping bot for XAUUSD using MetaTrader5 (MT5).

Përshëndetje — ky readme përshkruan konfigurimin, nisjen dhe praktikat e sigurisë.

## Overview

- Strategy: 5m EMA trend filter + 1m breakout scalp
- Execution: MetaTrader5 Python API
- Safety: `DRY_RUN` flag, daily loss guard, trading windows

## Requirements

- Python 3.10+ (tested with 3.13)
- Install dependencies:

```powershell
pip install -r requirements.txt
```

## Configuration

- Set MT5 credentials in environment variables (do NOT commit these):

```powershell
# $env:MT5_LOGIN="<login>"
# $env:MT5_PASSWORD="<password>"
# $env:MT5_SERVER="<server>"
```

- Key settings are in `src/main.py` (e.g. `DRY_RUN`, `SL_POINTS`, `TP_POINTS`, `DEFAULT_VOLUME`).

## Running

1. Open MetaTrader5 terminal and ensure it is logged into the demo account.
2. From project root (`XAUUSD-BOT`) set env vars in the same shell and run:

```powershell
cd "C:\path\to\XAUUSD-BOT"
# $env:MT5_LOGIN="102655814"
# $env:MT5_PASSWORD="<your password>"
# $env:MT5_SERVER="demo"
python -m src.main
```

- To run in simulation mode (no real orders), set `DRY_RUN = True` in `src/main.py`.

## Logs

- Decisions and trades are logged to `data/logs/bot_decisions.csv`.
- Tail logs in PowerShell:

```powershell
Get-Content -Path data\logs\bot_decisions.csv -Tail 50 -Wait
```

## Safety Notes

- Never commit credentials or secrets to the repository.
- Keep `DRY_RUN = True` while tuning. Only set `DRY_RUN = False` after careful validation on demo.
- Verify trading windows and daily loss limits before enabling live/demo execution.

## Development & Contribution

- Project layout: `src/`, `mt5/`, `strategy/`, `risk/`, `reporting/`, `data/`, `tests/`.
- Run tests (if available):

```powershell
pytest -q
```

## Git

- To commit and push changes:

```powershell
git add .
git commit -m "Describe changes"
git push origin main
```

If `git push` fails, check that a remote is configured and you have push permissions.

---

If you want, I can also add a CI check or a small `run_local.ps1` helper to simplify starting the bot.

