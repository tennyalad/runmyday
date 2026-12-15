"""Read-only Salesforce client.

SOQL is built here and executed by ``SalesforceClient.query``, which rejects
anything that is not a single SELECT. There is no create, update, or delete.
"""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

import httpx

from runmyday.config import Settings, reveal
from runmyday.crm.base import AccountMatch
from runmyday.crm.soql import (
    assert_read_only_soql,
    soql_date,
    soql_datetime,
    soql_like_contains,
)
from runmyday.domain import Account, Event, Opportunity, closed_stage
from runmyday.errors import ConfigError, SourceError
from runmyday.limits import RateLimiter
from runmyday.matching import (
    best_account,
    days_quiet,
    email_domain,
    external_domains,
    stale_cutoff,
    title_tokens,
    website_domain,
)

_PARTIAL = "Salesforce returned a partial page of results."


class QueryResult:
    def __init__(self, records: list[dict], truncated: bool) -> None:
        self.records = records
        self.truncated = truncated


class SalesforceClient:
    def __init__(
        self,
        *,
        instance_url: str,
        access_token: str,
        api_version: str,
        limiter: RateLimiter,
        http: httpx.Client,
        currency: str,
    ) -> None:
        self.instance_url = instance_url.rstrip("/")
        self.access_token = access_token
        self.api_version = api_version
        self.limiter = limiter
        self.http = http
        self.currency = currency
        self.truncated = False
        self._cache: dict[str, QueryResult] = {}

    def query(self, soql: str) -> QueryResult:
        statement = assert_read_only_soql(soql)
        cached = self._cache.get(statement)
        if cached is not None:
            return cached
        self.limiter.acquire()
        try:
            response = self.http.get(
                f"{self.instance_url}/services/data/{self.api_version}/query",
                params={"q": statement},
                headers={"Authorization": f"Bearer {self.access_token}"},
                timeout=20,
            )
        except httpx.HTTPError as exc:
            raise SourceError("Salesforce could not be reached.") from exc
        if response.status_code >= 400:
            raise SourceError(f"Salesforce rejected the query (HTTP {response.status_code}).")
        payload = response.json()
        records = list(payload.get("records") or [])
        truncated = not payload.get("done", True)
        if truncated:
            self.truncated = True
        result = QueryResult(records, truncated)
        self._cache[statement] = result
        return result


class SalesforceCRM:
    detail = "Salesforce"

    def __init__(self, client: SalesforceClient, user_email: str) -> None:
        self.client = client
        self._user_domain = email_domain(user_email)
        self.warnings: list[str] = []

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        http: httpx.Client | None = None,
    ) -> "SalesforceCRM":
        client_http = http or httpx.Client()
        version = _api_version(settings.salesforce_api_version)
        limiter = RateLimiter(
            settings.salesforce_rate_limit_calls,
            settings.salesforce_rate_limit_period_seconds,
        )
        token = reveal(settings.salesforce_access_token)
        instance = settings.salesforce_instance_url
        if token and instance:
            client = SalesforceClient(
                instance_url=_https_url(instance, "SALESFORCE_INSTANCE_URL"),
                access_token=token,
                api_version=version,
                limiter=limiter,
                http=client_http,
                currency=settings.salesforce_currency,
            )
            return cls(client, settings.user_email)
        if _password_ready(settings):
            access_token, instance_url = _password_grant(settings, client_http)
            client = SalesforceClient(
                instance_url=instance_url,
                access_token=access_token,
                api_version=version,
                limiter=limiter,
                http=client_http,
                currency=settings.salesforce_currency,
            )
            return cls(client, settings.user_email)
        raise ConfigError(
            "Salesforce is not configured. Set an access token and instance URL, "
            "or a connected app for the username-password flow."
        )

    def accounts_for_meetings(self, meetings: list[Event]) -> list[AccountMatch]:
        soql = self._account_query(meetings)
        if soql is None:
            return [AccountMatch(meeting, None, ()) for meeting in meetings]
        result = self.client.query(soql)
        self._note_truncation()
        accounts: list[Account] = []
        opportunities_by_account: dict[str, list[Opportunity]] = {}
        for record in result.records:
            account = _account(record)
            if account is None:
                continue
            accounts.append(account)
            opportunities_by_account[account.id] = _child_opportunities(
                record, account, self.client.currency
            )
        matches: list[AccountMatch] = []
        for meeting in meetings:
            account = best_account(accounts, meeting, self._user_domain)
            opportunities: tuple[Opportunity, ...] = ()
            if account is not None:
                opportunities = tuple(
                    opportunity
                    for opportunity in opportunities_by_account.get(account.id, [])
                    if not opportunity.is_closed
                )
            matches.append(AccountMatch(meeting, account, opportunities))
        return matches

    def stale_opportunities(self, *, as_of: datetime, stale_days: int) -> list[Opportunity]:
        cutoff = stale_cutoff(as_of, stale_days)
        soql = (
            "SELECT Id, Name, StageName, Amount, CloseDate, LastModifiedDate, NextStep, "
            "IsClosed, Account.Id, Account.Name "
            "FROM Opportunity "
            f"WHERE IsClosed = false AND LastModifiedDate < {soql_datetime(cutoff)} "
            "ORDER BY LastModifiedDate ASC LIMIT 50"
        )
        result = self.client.query(soql)
        self._note_truncation()
        rows = [
            opportunity
            for record in result.records
            if (opportunity := _opportunity(record, self.client.currency)) is not None
            and not opportunity.is_closed
            and days_quiet(opportunity.last_modified, as_of) >= stale_days
        ]
        return sorted(rows, key=lambda opportunity: opportunity.last_modified)

    def pipeline(self, *, month_start: date, month_end: date) -> list[Opportunity]:
        soql = (
            "SELECT Id, Name, StageName, Amount, CloseDate, LastModifiedDate, NextStep, "
            "IsClosed, Account.Id, Account.Name "
            "FROM Opportunity "
            "WHERE IsClosed = false "
            f"AND CloseDate >= {soql_date(month_start)} AND CloseDate <= {soql_date(month_end)} "
            "ORDER BY CloseDate ASC, Amount DESC LIMIT 100"
        )
        result = self.client.query(soql)
        self._note_truncation()
        rows = [
            opportunity
            for record in result.records
            if (opportunity := _opportunity(record, self.client.currency)) is not None
            and not opportunity.is_closed
            and month_start <= opportunity.close_date <= month_end
        ]
        return sorted(
            rows, key=lambda opportunity: (opportunity.close_date, -(opportunity.amount or 0))
        )

    def _account_query(self, meetings: list[Event]) -> str | None:
        clauses: list[str] = []
        seen: set[str] = set()
        for meeting in meetings:
            for domain in sorted(external_domains(meeting, self._user_domain)):
                _add(clauses, seen, f"Website LIKE {soql_like_contains(domain)}")
            for token in title_tokens(meeting.title):
                _add(clauses, seen, f"Name LIKE {soql_like_contains(token)}")
        if not clauses:
            return None
        where = " OR ".join(clauses[:20])
        return (
            "SELECT Id, Name, Industry, BillingCity, Website, "
            "(SELECT Id, Name, StageName, Amount, CloseDate, LastModifiedDate, NextStep, "
            "IsClosed FROM Opportunities WHERE IsClosed = false ORDER BY CloseDate LIMIT 10) "
            f"FROM Account WHERE {where} LIMIT 40"
        )

    def _note_truncation(self) -> None:
        if self.client.truncated and _PARTIAL not in self.warnings:
            self.warnings.append(_PARTIAL)


def _add(clauses: list[str], seen: set[str], clause: str) -> None:
    if clause not in seen:
        seen.add(clause)
        clauses.append(clause)


def _password_ready(settings: Settings) -> bool:
    return all(
        [
            settings.salesforce_client_id,
            reveal(settings.salesforce_client_secret),
            settings.salesforce_username,
            reveal(settings.salesforce_password),
        ]
    )


def _password_grant(settings: Settings, http: httpx.Client) -> tuple[str, str]:
    login = _https_url(settings.salesforce_login_url, "SALESFORCE_LOGIN_URL")
    password = (reveal(settings.salesforce_password) or "") + (
        reveal(settings.salesforce_security_token) or ""
    )
    try:
        response = http.post(
            f"{login}/services/oauth2/token",
            data={
                "grant_type": "password",
                "client_id": settings.salesforce_client_id,
                "client_secret": reveal(settings.salesforce_client_secret),
                "username": settings.salesforce_username,
                "password": password,
            },
            timeout=20,
        )
    except httpx.HTTPError as exc:
        raise ConfigError("Salesforce could not be reached to sign in.") from exc
    if response.status_code >= 400:
        raise ConfigError(
            "Salesforce login failed. Check the connected app and the user credentials."
        )
    body = response.json()
    token = body.get("access_token")
    instance = body.get("instance_url")
    if not token or not instance:
        raise ConfigError("Salesforce login did not return a session.")
    return token, _https_url(instance, "Salesforce instance URL")


def _account(record: dict) -> Account | None:
    if not record.get("Id") or not record.get("Name"):
        return None
    return Account(
        id=record["Id"],
        name=record["Name"],
        industry=record.get("Industry") or "",
        city=record.get("BillingCity") or "",
        website=website_domain(record.get("Website") or ""),
    )


def _child_opportunities(record: dict, account: Account, currency: str) -> list[Opportunity]:
    container = record.get("Opportunities") or {}
    children = container.get("records") if isinstance(container, dict) else None
    rows: list[Opportunity] = []
    for child in children or []:
        opportunity = _opportunity(
            child, currency, account_id=account.id, account_name=account.name
        )
        if opportunity is not None:
            rows.append(opportunity)
    return rows


def _opportunity(
    record: dict,
    currency: str,
    *,
    account_id: str | None = None,
    account_name: str | None = None,
) -> Opportunity | None:
    if not record.get("Id") or not record.get("CloseDate") or not record.get("LastModifiedDate"):
        return None
    account = record.get("Account") or {}
    stage = record.get("StageName") or ""
    try:
        close_date = date.fromisoformat(str(record["CloseDate"])[:10])
        modified = parse_salesforce_datetime(str(record["LastModifiedDate"]))
    except ValueError:
        return None
    return Opportunity(
        id=record["Id"],
        account_id=account_id or account.get("Id") or "",
        account_name=account_name or account.get("Name") or "",
        name=record.get("Name") or "(untitled)",
        stage=stage,
        amount=_amount(record.get("Amount")),
        currency=currency,
        close_date=close_date,
        last_modified=modified,
        next_step=record.get("NextStep"),
        is_closed=bool(record.get("IsClosed")) or closed_stage(stage),
    )


def parse_salesforce_datetime(value: str) -> datetime:
    text = value.strip()
    matched = re.search(r"([+-]\d{4})$", text)
    if matched:
        raw = matched.group(1)
        text = text[: -len(raw)] + raw[:3] + ":" + raw[3:]
    elif text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def _amount(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(Decimal(str(value)).quantize(Decimal("1")))
    except (InvalidOperation, ValueError):
        return None


def _api_version(value: str) -> str:
    text = value.strip()
    if not re.fullmatch(r"v?\d+\.\d+", text):
        raise ConfigError("SALESFORCE_API_VERSION should look like v62.0.")
    return text if text.startswith("v") else f"v{text}"


def _https_url(value: str, label: str) -> str:
    text = value.strip().rstrip("/")
    parsed = urlparse(text)
    if parsed.scheme != "https" or not parsed.netloc or any(char.isspace() for char in text):
        raise ConfigError(f"{label} must be an https URL.")
    return text
