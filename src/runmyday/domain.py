from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Event:
    id: str
    title: str
    start: datetime
    end: datetime
    attendees: tuple[str, ...]
    calendar_name: str
    notable: bool = True
    location: str | None = None
    all_day: bool = False


@dataclass(frozen=True)
class EmailThread:
    id: str
    subject: str
    sender_name: str
    sender_email: str
    received: datetime
    snippet: str
    awaiting_reply: bool


@dataclass(frozen=True)
class DatedAsk:
    id: str
    thread_id: str
    summary: str
    due: date
    requester: str


@dataclass(frozen=True)
class Account:
    id: str
    name: str
    industry: str
    city: str
    website: str


@dataclass(frozen=True)
class Opportunity:
    id: str
    account_id: str
    account_name: str
    name: str
    stage: str
    amount: int | None
    currency: str
    close_date: date
    last_modified: datetime
    next_step: str | None
    is_closed: bool


CLOSED_STAGES = frozenset({"closed won", "closed lost"})


def closed_stage(stage: str) -> bool:
    return stage.casefold() in CLOSED_STAGES
