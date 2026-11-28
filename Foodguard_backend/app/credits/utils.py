"""
Timezone and utility helpers for the Asia/Karachi (PKT) credit engine.
"""

from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo

SUPPORT_WHATSAPP = "+923251060775"
SUPPORT_EMAIL = "talhamudassar200@gmail.com"
DAILY_FREE_LIMIT = 5
TIMEZONE_PKT = "Asia/Karachi"


def get_today_pkt() -> date:
    """
    Returns the current date in Asia/Karachi (PKT) timezone.
    Always accurate (UTC+5 with no daylight saving time).
    """
    try:
        return datetime.now(ZoneInfo(TIMEZONE_PKT)).date()
    except Exception:
        return (datetime.now(timezone.utc) + timedelta(hours=5)).date()


def get_now_pkt() -> datetime:
    """
    Returns the current datetime in Asia/Karachi (PKT) timezone.
    """
    try:
        return datetime.now(ZoneInfo(TIMEZONE_PKT))
    except Exception:
        return datetime.now(timezone.utc) + timedelta(hours=5)
