"""The fictional day the demo and the evals share.

Northline Software, its customers, and the people named here are invented.
Nothing in this module is taken from a real org.
"""

import calendar
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from runmyday.domain import (
    Account,
    DatedAsk,
    EmailThread,
    Event,
    Opportunity,
    closed_stage,
)

USER_NAME = "Alex Okonkwo"
USER_EMAIL = "alex.okonkwo@northline.example"


@dataclass(frozen=True)
class EventSpec:
    id: str
    title: str
    day_offset: int
    start: str
    end: str
    attendees: tuple[str, ...]
    calendar_name: str
    notable: bool = True
    location: str | None = None


@dataclass(frozen=True)
class ThreadSpec:
    id: str
    subject: str
    sender_name: str
    sender_email: str
    day_offset: int
    at: str
    snippet: str
    awaiting_reply: bool


@dataclass(frozen=True)
class AskSpec:
    id: str
    thread_id: str
    summary: str
    due_offset: int
    requester: str


@dataclass(frozen=True)
class AccountSpec:
    id: str
    name: str
    industry: str
    city: str
    website: str


@dataclass(frozen=True)
class OpportunitySpec:
    id: str
    account_id: str
    name: str
    stage: str
    amount: int
    close_month: str
    close_day: int
    quiet_days: int
    next_step: str | None


@dataclass(frozen=True)
class World:
    today: date
    now: datetime
    timezone: ZoneInfo
    events: tuple[Event, ...]
    threads: tuple[EmailThread, ...]
    asks: tuple[DatedAsk, ...]
    accounts: tuple[Account, ...]
    opportunities: tuple[Opportunity, ...]


EVENT_SPECS: tuple[EventSpec, ...] = (
    EventSpec(
        "evt_standup",
        "Pipeline stand-up",
        0,
        "09:00",
        "09:25",
        (USER_EMAIL, "rina.adebayo@northline.example"),
        USER_NAME,
        notable=False,
        location="Northline office",
    ),
    EventSpec(
        "evt_pembroke",
        "Pembroke Logistics QBR",
        0,
        "09:30",
        "10:30",
        (USER_EMAIL, "jordan.hale@pembroke.example"),
        USER_NAME,
        location="Video call",
    ),
    EventSpec(
        "evt_pembroke_team",
        "Pembroke Logistics QBR",
        0,
        "09:30",
        "10:30",
        (USER_EMAIL, "jordan.hale@pembroke.example"),
        "Sales team",
        location="Video call",
    ),
    EventSpec(
        "evt_bramble",
        "Bramble Health discovery",
        0,
        "11:00",
        "11:45",
        (USER_EMAIL, "priya.shah@bramble.example"),
        USER_NAME,
        location="Video call",
    ),
    EventSpec(
        "evt_calder",
        "Calder & Finch security review",
        0,
        "11:30",
        "12:15",
        (USER_EMAIL, "owen.pirie@calderfinch.example"),
        USER_NAME,
        location="Video call",
    ),
    EventSpec(
        "evt_ivy",
        "Ivy Street Books proposal walkthrough",
        0,
        "13:30",
        "14:15",
        (USER_EMAIL, "samir.iqbal@ivystreetbooks.example"),
        USER_NAME,
        location="Video call",
    ),
    EventSpec(
        "evt_dunwich",
        "Dunwich Marine check-in",
        0,
        "15:00",
        "15:25",
        (USER_EMAIL, "helen.crowe@dunwichmarine.example"),
        USER_NAME,
        location="Video call",
    ),
    EventSpec(
        "evt_sable",
        "Intro with Sable Studio",
        0,
        "16:00",
        "16:20",
        (USER_EMAIL, "r.adebayo@sable.example"),
        USER_NAME,
        location="Video call",
    ),
    EventSpec(
        "evt_focus",
        "Focus: write the Bramble security answers",
        0,
        "16:30",
        "17:30",
        (USER_EMAIL,),
        USER_NAME,
        notable=False,
    ),
    EventSpec(
        "evt_quay",
        "Quay & Copper renewal",
        1,
        "10:00",
        "10:45",
        (USER_EMAIL, "nia.okoye@quayandcopper.example"),
        USER_NAME,
        location="Video call",
    ),
    EventSpec(
        "evt_lunch",
        "Lunch",
        1,
        "12:30",
        "13:15",
        (USER_EMAIL,),
        USER_NAME,
        notable=False,
    ),
    EventSpec(
        "evt_allhands",
        "Northline quarterly all-hands",
        2,
        "16:00",
        "17:00",
        (USER_EMAIL, "rina.adebayo@northline.example"),
        USER_NAME,
        location="Northline office",
    ),
    EventSpec(
        "evt_focus_later",
        "Focus time",
        2,
        "09:00",
        "11:00",
        (USER_EMAIL,),
        USER_NAME,
        notable=False,
    ),
    EventSpec(
        "evt_pembroke_steer",
        "Pembroke Logistics steering committee",
        3,
        "14:00",
        "15:00",
        (USER_EMAIL, "jordan.hale@pembroke.example"),
        USER_NAME,
        location="Video call",
    ),
)

THREAD_SPECS: tuple[ThreadSpec, ...] = (
    ThreadSpec(
        "thr_jordan",
        "QBR deck — one question",
        "Jordan Hale",
        "jordan.hale@pembroke.example",
        -1,
        "16:40",
        "Before the QBR, can you confirm whether the ERP connector is in scope? "
        "I would rather not discover it in the room.",
        True,
    ),
    ThreadSpec(
        "thr_finance",
        "February expenses",
        "Ruth Ellison",
        "ruth.ellison@northline.example",
        -1,
        "08:10",
        "Please submit your February expenses within two days so payroll can close the month.",
        True,
    ),
    ThreadSpec(
        "thr_priya",
        "Security questionnaire",
        "Priya Shah",
        "priya.shah@bramble.example",
        -2,
        "11:05",
        "Could you return the completed security questionnaire within the next four days? "
        "The review board meets after that.",
        True,
    ),
    ThreadSpec(
        "thr_samir",
        "Revised quote",
        "Samir Iqbal",
        "samir.iqbal@ivystreetbooks.example",
        -3,
        "09:15",
        "Are you able to send the revised quote in the next few days? "
        "We want to put it to the partners this week.",
        True,
    ),
    ThreadSpec(
        "thr_marcus",
        "Demo tenant certificate",
        "Marcus Adeyemi",
        "marcus.adeyemi@northline.example",
        -5,
        "09:00",
        "The demo tenant certificate lapsed yesterday. Can you renew it when you are in?",
        True,
    ),
    ThreadSpec(
        "thr_newsletter",
        "Northline Weekly",
        "Northline Weekly",
        "news@northline.example",
        -1,
        "07:00",
        "This week at Northline: a short round-up of product changes. No reply needed.",
        False,
    ),
    ThreadSpec(
        "thr_replied",
        "Check-in agenda",
        "Helen Crowe",
        "helen.crowe@dunwichmarine.example",
        -4,
        "15:10",
        "You replied yesterday: the agenda looks right. See you at the check-in.",
        False,
    ),
)

ASK_SPECS: tuple[AskSpec, ...] = (
    AskSpec("ask_cert", "thr_marcus", "Renew the demo tenant certificate", -1, "Marcus Adeyemi"),
    AskSpec(
        "ask_erp", "thr_jordan", "Confirm whether the ERP connector is in scope", 0, "Jordan Hale"
    ),
    AskSpec("ask_expenses", "thr_finance", "Submit February expenses", 2, "Ruth Ellison"),
    AskSpec("ask_quote", "thr_samir", "Send Ivy Street Books the revised quote", 3, "Samir Iqbal"),
    AskSpec(
        "ask_security",
        "thr_priya",
        "Return the Bramble Health security questionnaire",
        4,
        "Priya Shah",
    ),
)

ACCOUNT_SPECS: tuple[AccountSpec, ...] = (
    AccountSpec("acc_pembroke", "Pembroke Logistics", "Logistics", "London", "pembroke.example"),
    AccountSpec("acc_bramble", "Bramble Health", "Healthcare", "Manchester", "bramble.example"),
    AccountSpec("acc_calder", "Calder & Finch", "Legal services", "Bristol", "calderfinch.example"),
    AccountSpec("acc_ivy", "Ivy Street Books", "Retail", "Oxford", "ivystreetbooks.example"),
    AccountSpec("acc_dunwich", "Dunwich Marine", "Manufacturing", "Hull", "dunwichmarine.example"),
    AccountSpec("acc_quay", "Quay & Copper", "Hospitality", "Brighton", "quayandcopper.example"),
    AccountSpec("acc_hale", "Hale Archive", "Heritage", "York", "halearchive.example"),
    AccountSpec("acc_northline", "Northline Software", "Software", "London", "northline.example"),
)

OPPORTUNITY_SPECS: tuple[OpportunitySpec, ...] = (
    OpportunitySpec(
        "opp_pembroke",
        "acc_pembroke",
        "Fleet visibility rollout",
        "Negotiation",
        84000,
        "this",
        26,
        2,
        "Confirm ERP scope at the QBR",
    ),
    OpportunitySpec(
        "opp_bramble",
        "acc_bramble",
        "Patient intake",
        "Qualification",
        36000,
        "next",
        12,
        20,
        "Complete the security review",
    ),
    OpportunitySpec(
        "opp_calder",
        "acc_calder",
        "Matter workspace",
        "Needs Analysis",
        22000,
        "after",
        8,
        6,
        "Map the matter types",
    ),
    OpportunitySpec(
        "opp_ivy",
        "acc_ivy",
        "POS refresh",
        "Proposal",
        18500,
        "this",
        20,
        4,
        "Walk through the revised quote",
    ),
    OpportunitySpec(
        "opp_quay",
        "acc_quay",
        "Loyalty programme",
        "Proposal",
        27000,
        "next",
        18,
        40,
        "Send the renewal options",
    ),
    OpportunitySpec(
        "opp_dunwich",
        "acc_dunwich",
        "Service scheduling",
        "Prospecting",
        15000,
        "after",
        15,
        21,
        "Qualify the check-in",
    ),
    OpportunitySpec(
        "opp_hale",
        "acc_hale",
        "Reading room catalogue",
        "Negotiation",
        41000,
        "next",
        5,
        60,
        "Reconfirm the budget holder",
    ),
    OpportunitySpec(
        "opp_closed",
        "acc_northline",
        "Staff workspace licences",
        "Closed Won",
        9000,
        "this",
        4,
        1,
        None,
    ),
)


def catalogue_ids() -> dict[str, set[str]]:
    return {
        "calendar": {spec.id for spec in EVENT_SPECS},
        "email": {spec.id for spec in THREAD_SPECS} | {spec.id for spec in ASK_SPECS},
        "crm": {spec.id for spec in ACCOUNT_SPECS} | {spec.id for spec in OPPORTUNITY_SPECS},
    }


def materialise(today: date, tz: ZoneInfo, *, now: datetime | None = None) -> World:
    accounts = {
        spec.id: Account(
            id=spec.id,
            name=spec.name,
            industry=spec.industry,
            city=spec.city,
            website=spec.website,
        )
        for spec in ACCOUNT_SPECS
    }
    events = tuple(
        Event(
            id=spec.id,
            title=spec.title,
            start=_at(today, spec.day_offset, spec.start, tz),
            end=_at(today, spec.day_offset, spec.end, tz),
            attendees=spec.attendees,
            calendar_name=spec.calendar_name,
            notable=spec.notable,
            location=spec.location,
        )
        for spec in EVENT_SPECS
    )
    threads = tuple(
        EmailThread(
            id=spec.id,
            subject=spec.subject,
            sender_name=spec.sender_name,
            sender_email=spec.sender_email,
            received=_at(today, spec.day_offset, spec.at, tz),
            snippet=spec.snippet,
            awaiting_reply=spec.awaiting_reply,
        )
        for spec in THREAD_SPECS
    )
    asks = tuple(
        DatedAsk(
            id=spec.id,
            thread_id=spec.thread_id,
            summary=spec.summary,
            due=today + timedelta(days=spec.due_offset),
            requester=spec.requester,
        )
        for spec in ASK_SPECS
    )
    opportunities = []
    for spec in OPPORTUNITY_SPECS:
        account = accounts[spec.account_id]
        modified = datetime.combine(today - timedelta(days=spec.quiet_days), time(9, 0), tzinfo=tz)
        opportunities.append(
            Opportunity(
                id=spec.id,
                account_id=account.id,
                account_name=account.name,
                name=spec.name,
                stage=spec.stage,
                amount=spec.amount,
                currency="GBP",
                close_date=_close_date(today, spec.close_month, spec.close_day),
                last_modified=modified,
                next_step=spec.next_step,
                is_closed=closed_stage(spec.stage),
            )
        )
    return World(
        today=today,
        now=now or datetime.combine(today, time(7, 30), tzinfo=tz),
        timezone=tz,
        events=events,
        threads=threads,
        asks=asks,
        accounts=tuple(accounts.values()),
        opportunities=tuple(opportunities),
    )


def _at(today: date, offset: int, hhmm: str, tz: ZoneInfo) -> datetime:
    day = today + timedelta(days=offset)
    hour, minute = (int(part) for part in hhmm.split(":"))
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz)


def _close_date(today: date, month: str, day: int) -> date:
    shift = {"this": 0, "next": 1, "after": 2}[month]
    month_index = today.month - 1 + shift
    year = today.year + month_index // 12
    month_number = month_index % 12 + 1
    last = calendar.monthrange(year, month_number)[1]
    return date(year, month_number, min(day, last))
