from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    source: Literal["calendar", "email", "crm"]
    id: str


class ScheduleItem(BaseModel):
    event_id: str
    title: str
    start_label: str
    end_label: str
    day_label: str
    location: str | None = None
    attendees: list[str] = Field(default_factory=list)
    flags: list[Literal["duplicate", "clash"]] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    also_recorded_as: list[str] = Field(default_factory=list)
    clashes_with: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)


class WaitingItem(BaseModel):
    thread_id: str
    sender_name: str
    sender_email: str
    subject: str
    snippet: str
    received_label: str
    citations: list[Citation]


class DeadlineItem(BaseModel):
    ask_id: str
    summary: str
    requester: str
    due: date
    due_label: str
    overdue: bool
    citations: list[Citation]


class OpportunityItem(BaseModel):
    id: str
    name: str
    account_id: str
    account_name: str
    stage: str
    amount: int | None
    currency: str
    close_label: str
    quiet_for_days: int
    quiet: bool
    next_step: str | None = None
    citations: list[Citation]


class MeetingPrep(BaseModel):
    event_id: str
    title: str
    time_label: str
    account_id: str | None = None
    account_name: str | None = None
    account_meta: str | None = None
    gap: str | None = None
    opportunities: list[OpportunityItem] = Field(default_factory=list)
    citations: list[Citation]


class CRMSection(BaseModel):
    status: Literal["ok", "degraded", "failed", "off"]
    warnings: list[str] = Field(default_factory=list)
    meetings: list[MeetingPrep] = Field(default_factory=list)
    stale: list[OpportunityItem] = Field(default_factory=list)
    pipeline: list[OpportunityItem] = Field(default_factory=list)


class Narrative(BaseModel):
    today: str
    coming_up: str
    waiting: str
    deadlines: str
    crm: str


class SourceStatus(BaseModel):
    id: str
    label: str
    status: Literal["ok", "degraded", "failed", "off"]
    detail: str


class Briefing(BaseModel):
    generated_at: datetime
    date_label: str
    greeting: str
    sample_data: bool
    sample_notice: str | None
    composer: Literal["deterministic", "claude"]
    model: str | None
    assistant_note: str
    composer_note: str
    headline: str
    narrative: Narrative
    today: list[ScheduleItem]
    coming_up: list[ScheduleItem]
    waiting: list[WaitingItem]
    deadlines: list[DeadlineItem]
    crm: CRMSection | None
    sources: list[SourceStatus]
