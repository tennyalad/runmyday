"""Assemble a briefing from whatever the sources managed to return.

Each source is isolated. A failure becomes a status on the briefing and an
empty section, and the other sources are still read.
"""

import logging
from datetime import timedelta

from runmyday.briefing.classify import ClassifiedEvent, classify, group_is_notable
from runmyday.briefing.wording import (
    ASSISTANT_NOTE,
    DETERMINISTIC_NOTE,
    headline,
    narrative_for,
)
from runmyday.bundle import Bundle
from runmyday.domain import DatedAsk, EmailThread, Event, Opportunity
from runmyday.errors import public_detail
from runmyday.formatting import (
    due_label,
    format_day,
    format_short_date,
    format_time,
    greeting,
    received_label,
)
from runmyday.matching import days_quiet, email_domain, external_domains
from runmyday.models import (
    Briefing,
    Citation,
    CRMSection,
    DeadlineItem,
    MeetingPrep,
    OpportunityItem,
    ScheduleItem,
    SourceStatus,
    WaitingItem,
)
from runmyday.span import (
    ask_in_window,
    briefing_window,
    local_date,
    mailbox_since,
    month_bounds,
)

logger = logging.getLogger(__name__)


def compose(bundle: Bundle) -> Briefing:
    events, calendar_status = _load_calendar(bundle)
    threads, asks, email_status = _load_email(bundle)
    today_items, coming_up, today_events = _schedule(bundle, events)
    crm_section, crm_status = _load_crm(bundle, today_events)
    waiting = _waiting(bundle, threads)
    deadlines = _deadlines(bundle, asks)
    title = headline(today_items)
    story = narrative_for(
        today_items=today_items,
        coming_up=coming_up,
        waiting_count=len(waiting),
        waiting_name=waiting[0].sender_name if len(waiting) == 1 else None,
        deadlines_count=len(deadlines),
        overdue_count=sum(1 for item in deadlines if item.overdue),
        crm=crm_section,
        stale_days=bundle.settings.stale_days,
        coming_up_days=bundle.settings.coming_up_days,
    )
    return Briefing(
        generated_at=bundle.now,
        date_label=_date_label(bundle),
        greeting=greeting(bundle.now, bundle.settings.user_name),
        sample_data=bundle.settings.uses_sample_data(),
        sample_notice=_sample_notice(bundle),
        composer="deterministic",
        model=None,
        assistant_note=ASSISTANT_NOTE,
        composer_note=DETERMINISTIC_NOTE,
        headline=title,
        narrative=story,
        today=today_items,
        coming_up=coming_up,
        waiting=waiting,
        deadlines=deadlines,
        crm=crm_section,
        sources=[calendar_status, email_status, crm_status],
    )


def _date_label(bundle: Bundle) -> str:
    from runmyday.formatting import format_date

    return format_date(bundle.today)


def _sample_notice(bundle: Bundle) -> str | None:
    if bundle.settings.fully_sample():
        return "Sample data. Northline Software and everyone named here are fictional."
    if bundle.settings.uses_sample_data():
        return "Some sources are still sample data. Each source is labelled below."
    return None


def _load_calendar(bundle: Bundle) -> tuple[list[Event], SourceStatus]:
    start, end = briefing_window(bundle.today, bundle.tz, bundle.settings.coming_up_days)
    try:
        events = bundle.calendar.events_between(start, end)
    except Exception as exc:
        logger.warning("Calendar source failed: %s", public_detail(exc))
        return [], SourceStatus(
            id="calendar", label="Calendar", status="failed", detail=public_detail(exc)
        )
    return events, SourceStatus(
        id="calendar", label="Calendar", status="ok", detail=bundle.calendar.detail
    )


def _load_email(
    bundle: Bundle,
) -> tuple[list[EmailThread], list[DatedAsk], SourceStatus]:
    since = mailbox_since(bundle.today, bundle.tz)
    try:
        threads = bundle.email.threads_awaiting_reply(since=since)
        asks = bundle.email.dated_asks(since=since, today=bundle.today)
    except Exception as exc:
        logger.warning("Email source failed: %s", public_detail(exc))
        return (
            [],
            [],
            SourceStatus(id="email", label="Email", status="failed", detail=public_detail(exc)),
        )
    user = bundle.settings.user_email.casefold()
    threads = [thread for thread in threads if thread.sender_email.casefold() != user]
    asks = [ask for ask in asks if ask_in_window(ask.due, bundle.today)]
    return (
        threads,
        asks,
        SourceStatus(id="email", label="Email", status="ok", detail=bundle.email.detail),
    )


def _schedule(
    bundle: Bundle, events: list[Event]
) -> tuple[list[ScheduleItem], list[ScheduleItem], list[Event]]:
    today_events = [event for event in events if local_date(event.start, bundle.tz) == bundle.today]
    last_day = bundle.today + timedelta(days=bundle.settings.coming_up_days)
    later = [
        event for event in events if bundle.today < local_date(event.start, bundle.tz) <= last_day
    ]
    today_classified = classify(today_events, user_name=bundle.settings.user_name)
    later_classified = [
        item
        for item in classify(later, user_name=bundle.settings.user_name)
        if group_is_notable(item)
    ]
    return (
        [_schedule_item(bundle, item) for item in today_classified],
        [_schedule_item(bundle, item) for item in later_classified],
        [item.event for item in today_classified],
    )


def _schedule_item(bundle: Bundle, item: ClassifiedEvent) -> ScheduleItem:
    event = item.event
    user = bundle.settings.user_email.casefold()
    attendees = [address for address in event.attendees if address.casefold() != user]
    if event.all_day:
        start_label, end_label = "All day", ""
    else:
        start_label = format_time(event.start.astimezone(bundle.tz))
        end_label = format_time(event.end.astimezone(bundle.tz))
    citations = [Citation(source="calendar", id=event.id)]
    citations.extend(Citation(source="calendar", id=other) for other in item.also_recorded_as)
    return ScheduleItem(
        event_id=event.id,
        title=event.title,
        start_label=start_label,
        end_label=end_label,
        day_label=format_day(local_date(event.start, bundle.tz), today=bundle.today),
        location=event.location,
        attendees=attendees,
        flags=list(item.flags),  # type: ignore[arg-type]
        notes=list(item.notes),
        also_recorded_as=list(item.also_recorded_as),
        clashes_with=list(item.clashes_with),
        citations=citations,
    )


def _waiting(bundle: Bundle, threads: list[EmailThread]) -> list[WaitingItem]:
    ordered = sorted(threads, key=lambda thread: thread.received, reverse=True)
    return [
        WaitingItem(
            thread_id=thread.id,
            sender_name=thread.sender_name,
            sender_email=thread.sender_email,
            subject=thread.subject,
            snippet=thread.snippet,
            received_label=received_label(
                thread.received.astimezone(bundle.tz), today=bundle.today
            ),
            citations=[Citation(source="email", id=thread.id)],
        )
        for thread in ordered
    ]


def _deadlines(bundle: Bundle, asks: list[DatedAsk]) -> list[DeadlineItem]:
    items: list[DeadlineItem] = []
    for ask in sorted(asks, key=lambda item: (item.due, item.id)):
        label, overdue = due_label(ask.due, today=bundle.today)
        items.append(
            DeadlineItem(
                ask_id=ask.id,
                summary=ask.summary,
                requester=ask.requester,
                due=ask.due,
                due_label=label,
                overdue=overdue,
                citations=[
                    Citation(source="email", id=ask.id),
                    Citation(source="email", id=ask.thread_id),
                ],
            )
        )
    return items


def _load_crm(bundle: Bundle, meetings: list[Event]) -> tuple[CRMSection | None, SourceStatus]:
    if bundle.settings.crm_source == "off":
        return None, SourceStatus(id="crm", label="CRM", status="off", detail="Turned off")
    if bundle.crm is None:
        detail = bundle.crm_error or "The CRM is unavailable."
        section = CRMSection(status="failed", warnings=[detail])
        return section, SourceStatus(id="crm", label="CRM", status="failed", detail=detail)

    warnings: list[str] = []

    def attempt(label: str, fn, empty):
        try:
            return fn()
        except Exception as exc:
            logger.warning("CRM %s failed: %s", label, public_detail(exc))
            warnings.append(f"{label} unavailable ({public_detail(exc)}).")
            return empty

    matches = attempt("Account match", lambda: bundle.crm.accounts_for_meetings(meetings), [])
    stale = attempt(
        "Stale opportunities",
        lambda: bundle.crm.stale_opportunities(
            as_of=bundle.now, stale_days=bundle.settings.stale_days
        ),
        [],
    )
    month_start, month_end = month_bounds(bundle.today)
    pipeline = attempt(
        "Pipeline",
        lambda: bundle.crm.pipeline(month_start=month_start, month_end=month_end),
        [],
    )
    hard_failures = len(warnings)
    warnings.extend(getattr(bundle.crm, "warnings", []))
    if hard_failures == 3:
        status = "failed"
        detail = "The CRM could not be read."
    elif warnings:
        status = "degraded"
        detail = "Part of the CRM could not be read."
    else:
        status = "ok"
        detail = bundle.crm.detail
    section = CRMSection(
        status=status,  # type: ignore[arg-type]
        warnings=warnings,
        meetings=_preps(bundle, matches),
        stale=[_opportunity(bundle, opportunity) for opportunity in stale],
        pipeline=[_opportunity(bundle, opportunity) for opportunity in pipeline],
    )
    return section, SourceStatus(id="crm", label="CRM", status=status, detail=detail)  # type: ignore[arg-type]


def _preps(bundle: Bundle, matches) -> list[MeetingPrep]:
    user_domain = email_domain(bundle.settings.user_email)
    preps: list[MeetingPrep] = []
    for match in matches:
        event = match.meeting
        external = external_domains(event, user_domain)
        if match.account is None and not external:
            continue
        citations = [Citation(source="calendar", id=event.id)]
        opportunities = [_opportunity(bundle, opportunity) for opportunity in match.opportunities]
        account_id = None
        account_name = None
        account_meta = None
        gap = None
        if match.account is not None:
            account_id = match.account.id
            account_name = match.account.name
            account_meta = f"{match.account.industry} · {match.account.city}"
            citations.append(Citation(source="crm", id=match.account.id))
            for opportunity in match.opportunities:
                citations.append(Citation(source="crm", id=opportunity.id))
        else:
            gap = "No account matched this meeting."
        start = format_time(event.start.astimezone(bundle.tz))
        end = format_time(event.end.astimezone(bundle.tz))
        preps.append(
            MeetingPrep(
                event_id=event.id,
                title=event.title,
                time_label="All day" if event.all_day else f"{start}–{end}",
                account_id=account_id,
                account_name=account_name,
                account_meta=account_meta,
                gap=gap,
                opportunities=opportunities,
                citations=citations,
            )
        )
    return preps


def _opportunity(bundle: Bundle, opportunity: Opportunity) -> OpportunityItem:
    quiet_for = days_quiet(opportunity.last_modified, bundle.now)
    return OpportunityItem(
        id=opportunity.id,
        name=opportunity.name,
        account_id=opportunity.account_id,
        account_name=opportunity.account_name,
        stage=opportunity.stage,
        amount=opportunity.amount,
        currency=opportunity.currency,
        close_label=format_short_date(opportunity.close_date, today=bundle.today),
        quiet_for_days=quiet_for,
        quiet=quiet_for >= bundle.settings.stale_days,
        next_step=opportunity.next_step,
        citations=[
            Citation(source="crm", id=opportunity.id),
            Citation(source="crm", id=opportunity.account_id),
        ],
    )
