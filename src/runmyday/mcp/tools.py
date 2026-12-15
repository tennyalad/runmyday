"""Salesforce tool functions shared by the MCP server.

Every tool is read-only. ``run_read_only_soql`` rejects writes before it looks
at credentials, so a delete never waits on a login.
"""

import json
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from runmyday.config import Settings
from runmyday.crm.salesforce import SalesforceCRM
from runmyday.crm.soql import assert_read_only_soql
from runmyday.domain import Event
from runmyday.errors import ConfigError, RunMyDayError, SoqlRejected
from runmyday.span import month_bounds

TOOL_NAMES = (
    "get_accounts_for_meeting",
    "get_stale_opportunities",
    "get_pipeline",
    "run_read_only_soql",
)

_state: dict[str, object] = {}


def reset_client() -> None:
    _state.clear()


def get_accounts_for_meeting(
    meeting_title: str,
    attendee_emails: list[str] | None = None,
) -> str:
    """Find accounts and open opportunities for a meeting title and attendees. Read-only."""

    crm, error = _client()
    if crm is None:
        return _error(error or "Salesforce is not configured.")
    settings = Settings()
    now = datetime.now(ZoneInfo(settings.timezone))
    meeting = Event(
        id="meeting",
        title=meeting_title,
        start=now,
        end=now,
        attendees=tuple(attendee_emails or ()),
        calendar_name="Meeting",
    )
    try:
        matches = crm.accounts_for_meetings([meeting])
    except RunMyDayError as exc:
        return _error(exc.safe_message)
    records = []
    for match in matches:
        records.append(
            {
                "meeting": match.meeting.title,
                "account": None
                if match.account is None
                else {
                    "id": match.account.id,
                    "name": match.account.name,
                    "industry": match.account.industry,
                    "city": match.account.city,
                },
                "opportunities": [_opportunity(opportunity) for opportunity in match.opportunities],
            }
        )
    return _ok(records)


def get_stale_opportunities(stale_days: int = 21) -> str:
    """List open opportunities that have not been updated in stale_days. Read-only."""

    if stale_days < 1:
        return _error("stale_days must be at least 1.")
    crm, error = _client()
    if crm is None:
        return _error(error or "Salesforce is not configured.")
    settings = Settings()
    as_of = datetime.now(ZoneInfo(settings.timezone))
    try:
        rows = crm.stale_opportunities(as_of=as_of, stale_days=stale_days)
    except RunMyDayError as exc:
        return _error(exc.safe_message)
    return _ok([_opportunity(row) for row in rows])


def get_pipeline(close_month: str = "") -> str:
    """List open opportunities closing in YYYY-MM. Defaults to this month. Read-only."""

    crm, error = _client()
    if crm is None:
        return _error(error or "Salesforce is not configured.")
    settings = Settings()
    today = datetime.now(ZoneInfo(settings.timezone)).date()
    try:
        start, end = _month(close_month, today)
        rows = crm.pipeline(month_start=start, month_end=end)
    except RunMyDayError as exc:
        return _error(exc.safe_message)
    return _ok([_opportunity(row) for row in rows])


def run_read_only_soql(query: str) -> str:
    """Run one SOQL SELECT, capped at 200 rows when no LIMIT is given. Writes are rejected."""

    try:
        assert_read_only_soql(query)
    except SoqlRejected as exc:
        return _error(exc.safe_message)
    crm, error = _client()
    if crm is None:
        return _error(error or "Salesforce is not configured.")
    try:
        result = crm.client.query(query)
    except RunMyDayError as exc:
        return _error(exc.safe_message)
    return _ok(result.records, truncated=result.truncated)


def _client() -> tuple[SalesforceCRM | None, str | None]:
    if "ready" in _state:
        return _state.get("crm"), _state.get("error")  # type: ignore[return-value]
    try:
        crm = SalesforceCRM.from_settings(Settings())
    except RunMyDayError as exc:
        _state["ready"] = True
        _state["crm"] = None
        _state["error"] = exc.safe_message
        return None, exc.safe_message
    _state["ready"] = True
    _state["crm"] = crm
    _state["error"] = None
    return crm, None


def _month(close_month: str, today: date) -> tuple[date, date]:
    if not close_month.strip():
        return month_bounds(today)
    if not re.fullmatch(r"\d{4}-\d{2}", close_month.strip()):
        raise ConfigError("close_month must be YYYY-MM.")
    year, month = (int(part) for part in close_month.split("-"))
    try:
        start = date(year, month, 1)
    except ValueError as exc:
        raise ConfigError("close_month must be YYYY-MM.") from exc
    return month_bounds(start)


def _opportunity(opportunity) -> dict:
    return {
        "id": opportunity.id,
        "name": opportunity.name,
        "account_id": opportunity.account_id,
        "account_name": opportunity.account_name,
        "stage": opportunity.stage,
        "amount": opportunity.amount,
        "currency": opportunity.currency,
        "close_date": opportunity.close_date.isoformat(),
        "last_modified": opportunity.last_modified.isoformat(),
        "next_step": opportunity.next_step,
    }


def _ok(records, **extra) -> str:
    return json.dumps({"ok": True, "records": records, **extra}, default=str)


def _error(message: str) -> str:
    return json.dumps({"ok": False, "error": message, "records": []})
