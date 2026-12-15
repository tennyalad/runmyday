from datetime import date, datetime

from runmyday.domain import DatedAsk, EmailThread, Event


class DemoCalendar:
    detail = "Sample calendar"

    def __init__(self, events: list[Event]) -> None:
        self._events = events

    def events_between(self, start: datetime, end: datetime) -> list[Event]:
        return [event for event in self._events if event.start < end and event.end > start]


class DemoEmail:
    detail = "Sample mailbox"

    def __init__(self, threads: list[EmailThread], asks: list[DatedAsk]) -> None:
        self._threads = threads
        self._asks = asks

    def threads_awaiting_reply(self, *, since: datetime) -> list[EmailThread]:
        waiting = [
            thread for thread in self._threads if thread.awaiting_reply and thread.received >= since
        ]
        return sorted(waiting, key=lambda thread: thread.received, reverse=True)

    def dated_asks(self, *, since: datetime, today: date) -> list[DatedAsk]:
        del since, today
        return list(self._asks)
