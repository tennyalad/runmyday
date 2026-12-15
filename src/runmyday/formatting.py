from datetime import date, datetime

_SMALL = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
}


def spell(count: int) -> str:
    return _SMALL.get(count, str(count))


def join_and(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def format_date(value: date) -> str:
    return f"{value.strftime('%A')} {value.day} {value.strftime('%B %Y')}"


def format_short_date(value: date, *, today: date) -> str:
    if value.year == today.year:
        return f"{value.day} {value.strftime('%B')}"
    return f"{value.day} {value.strftime('%B %Y')}"


def format_day(value: date, *, today: date) -> str:
    if value == today:
        return "Today"
    if (value - today).days == 1:
        return "Tomorrow"
    if value.year == today.year:
        return f"{value.strftime('%A')} {value.day} {value.strftime('%B')}"
    return format_date(value)


def format_time(value: datetime) -> str:
    return value.strftime("%H:%M")


def received_label(value: datetime, *, today: date) -> str:
    day = value.date()
    if day == today:
        return "Today"
    if (today - day).days == 1:
        return "Yesterday"
    if day.year == today.year:
        return f"{day.strftime('%A')} {day.day} {day.strftime('%B')}"
    return format_date(day)


def due_label(value: date, *, today: date) -> tuple[str, bool]:
    if value == today:
        return "Due today", False
    if (value - today).days == 1:
        return "Due tomorrow", False
    if value < today:
        pretty = (
            format_date(value)
            if value.year != today.year
            else (f"{value.strftime('%A')} {value.day} {value.strftime('%B')}")
        )
        return f"Overdue · {pretty}", True
    pretty = format_day(value, today=today)
    return f"Due {pretty}", False


def greeting(moment: datetime, name: str) -> str:
    hour = moment.hour
    if hour < 12:
        period = "morning"
    elif hour < 17:
        period = "afternoon"
    else:
        period = "evening"
    first = name.strip().split()[0] if name.strip() else "there"
    return f"Good {period}, {first}."
