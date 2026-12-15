"""Read-only tools the briefing agent can call.

The rows on the page are still built by the composer. These tools let the model
read the same sources, then the verified classification, before it writes prose.
"""

import json
from datetime import timedelta

from runmyday.briefing.compose import compose
from runmyday.bundle import Bundle
from runmyday.domain import Event
from runmyday.errors import public_detail
from runmyday.span import briefing_window, local_date, mailbox_since

READ_TOOLS = (
    "get_today_events",
    "get_upcoming_events",
    "get_threads_awaiting_reply",
    "get_dated_asks",
    "get_verified_briefing",
)
CRM_TOOL = "get_crm_context"
SUBMIT_TOOL = "submit_narrative"


class ToolContext:
    def __init__(self, bundle: Bundle) -> None:
        self.bundle = bundle
        self.called: set[str] = set()
        self.submitted: dict | None = None
        self._verified = None

    @property
    def required(self) -> set[str]:
        names = set(READ_TOOLS)
        if self.bundle.settings.crm_source != "off":
            names.add(CRM_TOOL)
        return names

    def dispatch(self, name: str, arguments: dict) -> dict:
        self.called.add(name)
        if name == SUBMIT_TOOL:
            missing = sorted(self.required - self.called)
            if missing:
                return {
                    "ok": False,
                    "error": "Call the remaining read tools first.",
                    "missing": missing,
                }
            self.submitted = arguments
            return {"ok": True}
        handler = _HANDLERS.get(name)
        if handler is None:
            return {"ok": False, "error": "Unknown tool."}
        try:
            payload = handler(self, arguments or {})
        except Exception as exc:
            return {"ok": False, "error": public_detail(exc)}
        payload["ok"] = True
        return payload


def tool_schemas(crm_enabled: bool) -> list[dict]:
    schemas = [
        _empty(
            "get_today_events",
            "Read today's calendar events, in the order they were stored. Read-only.",
        ),
        _empty(
            "get_upcoming_events",
            "Read notable events over the next few days. Read-only.",
        ),
        _empty(
            "get_threads_awaiting_reply",
            "Read email threads where someone is waiting on a reply. Read-only.",
        ),
        _empty(
            "get_dated_asks",
            "Read dated requests found in the mailbox. Read-only.",
        ),
        _empty(
            "get_verified_briefing",
            "Read the classified briefing. Follow this for duplicates, clashes, "
            "stale deals, and the pipeline. Read-only.",
        ),
    ]
    if crm_enabled:
        schemas.append(
            _empty(
                CRM_TOOL,
                "Read account matches for today's meetings, stale opportunities, "
                "and this month's pipeline. Read-only.",
            )
        )
    schemas.append(
        {
            "name": SUBMIT_TOOL,
            "description": (
                "Submit the wording only. The rows are already fixed. "
                "Call this once, after every read tool."
            ),
            "input_schema": {
                "type": "object",
                "additionalProperties": False,
                "required": ["headline", "today", "coming_up", "waiting", "deadlines", "crm"],
                "properties": {
                    "headline": {"type": "string"},
                    "today": {"type": "string"},
                    "coming_up": {"type": "string"},
                    "waiting": {"type": "string"},
                    "deadlines": {"type": "string"},
                    "crm": {"type": "string"},
                },
            },
        }
    )
    return schemas


def _empty(name: str, description: str) -> dict:
    return {
        "name": name,
        "description": description,
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    }


def _today(ctx: ToolContext, arguments: dict) -> dict:
    del arguments
    events = _events(ctx)
    rows = [
        _event_row(event)
        for event in events
        if local_date(event.start, ctx.bundle.tz) == ctx.bundle.today
    ]
    return {"events": rows}


def _upcoming(ctx: ToolContext, arguments: dict) -> dict:
    del arguments
    last = ctx.bundle.today + timedelta(days=ctx.bundle.settings.coming_up_days)
    rows = [
        _event_row(event)
        for event in _events(ctx)
        if ctx.bundle.today < local_date(event.start, ctx.bundle.tz) <= last and event.notable
    ]
    return {"events": rows}


def _threads(ctx: ToolContext, arguments: dict) -> dict:
    del arguments
    since = mailbox_since(ctx.bundle.today, ctx.bundle.tz)
    threads = ctx.bundle.email.threads_awaiting_reply(since=since)
    return {
        "threads": [
            {
                "id": thread.id,
                "subject": thread.subject,
                "from": thread.sender_name,
                "email": thread.sender_email,
                "snippet": thread.snippet,
                "received": thread.received.isoformat(),
            }
            for thread in threads
        ]
    }


def _asks(ctx: ToolContext, arguments: dict) -> dict:
    del arguments
    since = mailbox_since(ctx.bundle.today, ctx.bundle.tz)
    asks = ctx.bundle.email.dated_asks(since=since, today=ctx.bundle.today)
    return {
        "asks": [
            {
                "id": ask.id,
                "thread_id": ask.thread_id,
                "summary": ask.summary,
                "due": ask.due.isoformat(),
                "requester": ask.requester,
            }
            for ask in asks
        ]
    }


def _verified(ctx: ToolContext, arguments: dict) -> dict:
    del arguments
    briefing = ctx._verified or compose(ctx.bundle)
    ctx._verified = briefing
    payload = briefing.model_dump(mode="json")
    return {
        "headline": payload["headline"],
        "today": payload["today"],
        "coming_up": payload["coming_up"],
        "waiting": payload["waiting"],
        "deadlines": payload["deadlines"],
        "crm": payload["crm"],
    }


def _crm(ctx: ToolContext, arguments: dict) -> dict:
    del arguments
    if ctx.bundle.crm is None:
        return {"enabled": False, "error": ctx.bundle.crm_error or "CRM is off."}
    verified = _verified(ctx, {})
    return {"enabled": True, "crm": verified["crm"]}


def _events(ctx: ToolContext) -> list[Event]:
    start, end = briefing_window(
        ctx.bundle.today, ctx.bundle.tz, ctx.bundle.settings.coming_up_days
    )
    return ctx.bundle.calendar.events_between(start, end)


def _event_row(event: Event) -> dict:
    return {
        "id": event.id,
        "title": event.title,
        "start": event.start.isoformat(),
        "end": event.end.isoformat(),
        "calendar": event.calendar_name,
        "attendees": list(event.attendees),
        "all_day": event.all_day,
    }


_HANDLERS = {
    "get_today_events": _today,
    "get_upcoming_events": _upcoming,
    "get_threads_awaiting_reply": _threads,
    "get_dated_asks": _asks,
    "get_verified_briefing": _verified,
    CRM_TOOL: _crm,
}


def dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)
