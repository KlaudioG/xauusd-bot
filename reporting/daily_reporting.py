"""
reporting/daily_reporting.py

Qëllimi:
- Gjenerimi i raporteve ditore për performance.
- Përmbledhje të statistikave të trades.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List
import pandas as pd

from src.config import Config


class DailyReporter:
    """Gjeneron raporte ditore."""

    @staticmethod
    def read_logs(date: Optional[datetime] = None) -> pd.DataFrame:
        """Lexo bot_decisions.csv për një ditë specifike."""
        if not Config.LOG_PATH.exists():
            return pd.DataFrame()

        df = pd.read_csv(Config.LOG_PATH)
        if df.empty:
            return df

        if date is None:
            date = datetime.now()

        date_str = date.date().isoformat()
        df["ts"] = pd.to_datetime(df["ts"])
        df_today = df[df["ts"].dt.date == date.date()]

        return df_today

    @staticmethod
    def get_daily_stats(date: Optional[datetime] = None) -> Dict:
        """Merr statistikat ditore të performance-it."""
        df = DailyReporter.read_logs(date)

        if df.empty:
            return {
                "date": (date or datetime.now()).date().isoformat(),
                "total_actions": 0,
                "trades_sent": 0,
                "signals_generated": 0,
                "skipped": 0,
                "disabled_time": 0,
                "daily_loss_limit_hits": 0,
            }

        stats = {
            "date": (date or datetime.now()).date().isoformat(),
            "total_actions": len(df),
            "trades_sent": len(df[df["action"] == "TRADE_SENT"]),
            "signals_generated": len(df[df["action"] == "NO_SIGNAL"]),
            "skipped": len(df[df["action"] == "SKIP"]),
            "disabled_time": len(df[df["action"] == "DISABLED"]),
            "daily_loss_limit_hits": len(df[df["action"] == "DAILY_LOCK_CLOSE_ALL"]),
        }

        return stats

    @staticmethod
    def generate_daily_report(date: Optional[datetime] = None) -> str:
        """Gjeneron raportin ditor plotë si string."""
        date = date or datetime.now()
        date_str = date.date().isoformat()

        stats = DailyReporter.get_daily_stats(date)
        df = DailyReporter.read_logs(date)

        report = f"""
{'=' * 60}
DAILY TRADING REPORT
{date_str}
{'=' * 60}

SUMMARY
-------
Total Actions: {stats['total_actions']}
Trades Sent: {stats['trades_sent']}
No Signal Events: {stats['signals_generated']}
Skipped Events: {stats['skipped']}
Disabled Time (min): {stats['disabled_time']}
Daily Loss Limit Hits: {stats['daily_loss_limit_hits']}

"""

        if not df.empty and "action" in df.columns:
            trades_df = df[df["action"] == "TRADE_SENT"]
            if not trades_df.empty:
                report += "TRADES EXECUTED\n"
                report += "-" * 60 + "\n"
                for _, trade in trades_df.iterrows():
                    report += f"Time: {trade.get('ts', 'N/A')}\n"
                    report += f"  Side: {trade.get('side', 'N/A')}\n"
                    report += f"  SL: {trade.get('sl', 'N/A')}, TP: {trade.get('tp', 'N/A')}\n"
                    report += f"  Result: {trade.get('ok', 'N/A')}\n"
                    if "reason" in trade.index:
                        report += f"  Reason: {trade.get('reason', 'N/A')}\n"
                    report += "\n"

        report += f"{'=' * 60}\n"
        return report

    @staticmethod
    def save_daily_report(date: Optional[datetime] = None) -> Optional[Path]:
        """Ruaj raportin ditor në një file."""
        report_text = DailyReporter.generate_daily_report(date)

        date = date or datetime.now()
        report_path = Config.REPORTS_DIR / \
            f"report_{date.date().isoformat()}.txt"

        try:
            with open(report_path, "w") as f:
                f.write(report_text)
            return report_path
        except Exception as e:
            print(f"Error saving report: {e}")
            return None

    @staticmethod
    def print_daily_report(date: Optional[datetime] = None) -> None:
        """Printi raportin ditor në console."""
        report = DailyReporter.generate_daily_report(date)
        print(report)
