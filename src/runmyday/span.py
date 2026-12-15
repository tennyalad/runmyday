from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

MAILBOX_DAYS = 21
ASK_PAST_DAYS = 14
ASK_FUTURE_DAYS = 21


def briefing_window(today: date, tz: ZoneInfo, coming_up_days: int) -> tuple[datetime, datetime]:
    start = datetime.combine(today, time.min, tzinfo=tz)
    end = start + timedelta(days=coming_up_days + 1)
    return start, end


def mailbox_since(today: date, tz: ZoneInfo, days: int = MAILBOX_DAYS) -> datetime:
    start = datetime.combine(today, time.min, tzinfo=tz)
    return start - timedelta(days=days)


def local_date(value: datetime, tz: ZoneInfo) -> date:
    if value.tzinfo is None:
        return value.date()
    return value.astimezone(tz).date()


def month_bounds(today: date) -> tuple[date, date]:
    start = today.replace(day=1)
    if start.month == 12:
        next_month = date(start.year + 1, 1, 1)
    else:
        next_month = date(start.year, start.month + 1, 1)
    return start, next_month - timedelta(days=1)


def ask_in_window(due: date, today: date) -> bool:
    delta = (due - today).days
    return -ASK_PAST_DAYS <= delta <= ASK_FUTURE_DAYS
