from datetime import date, datetime
from typing import Protocol

from runmyday.domain import DatedAsk, EmailThread, Event


class CalendarSource(Protocol):
    detail: str

    def events_between(self, start: datetime, end: datetime) -> list[Event]:
        """Events that overlap the half-open window. Read-only."""


class EmailSource(Protocol):
    detail: str

    def threads_awaiting_reply(self, *, since: datetime) -> list[EmailThread]:
        """Threads where somebody else is waiting. Read-only."""

    def dated_asks(self, *, since: datetime, today: date) -> list[DatedAsk]:
        """Dated requests found in the mailbox. Read-only."""
