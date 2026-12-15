"""A conservative date parser for mailbox text.

It looks for an explicit date or a weekday introduced by "by", "on", "before",
or "due". It does not infer a deadline from tone.
"""

import re
from datetime import date, timedelta

_WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}
_MONTHS = {
    name.lower(): index
    for index, name in enumerate(
        (
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ),
        start=1,
    )
}
_MONTHS.update({name[:3]: number for name, number in list(_MONTHS.items())})

_NUMERIC = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b")
_MONTH_YEAR = re.compile(
    r"\b(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d{4})\b",
    re.IGNORECASE,
)
_MONTH_ONLY = re.compile(r"\b(\d{1,2})\s+([A-Za-z]{3,9})\b", re.IGNORECASE)
_WEEKDAY = re.compile(
    r"\b(?:by|on|before|due)\s+(?:this\s+)?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    re.IGNORECASE,
)


def extract_due_date(text: str, today: date) -> date | None:
    found = _candidates(text, today)
    window = [item for item in found if -14 <= (item - today).days <= 60]
    if not window:
        return None
    return min(window)


def _candidates(text: str, today: date) -> list[date]:
    found: list[date] = []
    for day, month, year in _NUMERIC.findall(text):
        parsed = _safe_date(int(year), int(month), int(day))
        if parsed:
            found.append(parsed)
    for day, month_name, year in _MONTH_YEAR.findall(text):
        month = _MONTHS.get(month_name.lower())
        if month is None:
            continue
        parsed = _safe_date(int(year), month, int(day))
        if parsed:
            found.append(parsed)
    for day, month_name in _MONTH_ONLY.findall(text):
        month = _MONTHS.get(month_name.lower())
        if month is None:
            continue
        found.append(_infer_year(today, month, int(day)))
    for weekday in _WEEKDAY.findall(text):
        target = _WEEKDAYS[weekday.lower()]
        delta = (target - today.weekday()) % 7
        found.append(today + timedelta(days=delta))
    return found


def _infer_year(today: date, month: int, day: int) -> date:
    parsed = _safe_date(today.year, month, day)
    if parsed is None:
        return today
    if (parsed - today).days < -14:
        following = _safe_date(today.year + 1, month, day)
        return following or parsed
    return parsed


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None
