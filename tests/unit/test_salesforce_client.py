from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
import pytest

from runmyday.config import Settings
from runmyday.crm.salesforce import QueryResult, SalesforceClient, SalesforceCRM
from runmyday.domain import Event
from runmyday.errors import ConfigError, SoqlRejected, SourceError
from runmyday.limits import RateLimiter


class RecordingLimiter:
    def __init__(self) -> None:
        self.calls = 0

    def acquire(self) -> None:
        self.calls += 1


def _client(handler, limiter=None):
    return SalesforceClient(
        instance_url="https://example.my.salesforce.com",
        access_token="tok",
        api_version="v62.0",
        limiter=limiter or RateLimiter(10, 10),
        http=httpx.Client(transport=httpx.MockTransport(handler)),
        currency="GBP",
    )


def test_a_write_never_reaches_the_network():
    def handler(request):
        raise AssertionError(f"network was called for {request.url}")

    client = _client(handler)
    with pytest.raises(SoqlRejected):
        client.query("DELETE FROM Account")


def test_query_sends_the_bearer_token_and_caches_the_statement():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"done": True, "records": [{"Id": "001"}]})

    limiter = RecordingLimiter()
    client = _client(handler, limiter)
    first = client.query("SELECT Id FROM Account")
    second = client.query("SELECT Id FROM Account")
    assert first.records == second.records == [{"Id": "001"}]
    assert len(seen) == 1
    assert limiter.calls == 1
    assert seen[0].headers["Authorization"] == "Bearer tok"
    assert seen[0].url.params["q"].endswith("LIMIT 200")


def test_http_error_does_not_include_the_response_body():
    def handler(request):
        return httpx.Response(401, json={"message": "session SECRET"})

    client = _client(handler)
    with pytest.raises(SourceError) as caught:
        client.query("SELECT Id FROM Account")
    assert "SECRET" not in caught.value.safe_message
    assert "401" in caught.value.safe_message


def test_password_grant_uses_the_returned_instance():
    def handler(request):
        if request.url.path.endswith("/token"):
            body = request.content.decode()
            assert "passwordtoken" in body
            return httpx.Response(
                200,
                json={
                    "access_token": "session",
                    "instance_url": "https://example.my.salesforce.com",
                },
            )
        assert request.headers["Authorization"] == "Bearer session"
        assert request.url.host == "example.my.salesforce.com"
        return httpx.Response(200, json={"done": False, "records": []})

    settings = Settings(
        salesforce_client_id="client",
        salesforce_client_secret="secret",
        salesforce_username="user@example.com",
        salesforce_password="password",
        salesforce_security_token="token",
        salesforce_login_url="https://login.salesforce.com",
        user_email="alex.okonkwo@northline.example",
    )
    http = httpx.Client(transport=httpx.MockTransport(handler))
    crm = SalesforceCRM.from_settings(settings, http=http)
    result = crm.client.query("SELECT Id FROM Account")
    assert isinstance(result, QueryResult)
    assert result.truncated is True
    crm.stale_opportunities(
        as_of=datetime(2026, 6, 15, 7, 30, tzinfo=ZoneInfo("Europe/London")),
        stale_days=21,
    )
    assert any("partial page" in warning for warning in crm.warnings)


def test_access_token_path_does_not_call_the_token_endpoint():
    def handler(request):
        if request.url.path.endswith("/token"):
            raise AssertionError("token endpoint")
        return httpx.Response(200, json={"done": True, "records": []})

    settings = Settings(
        salesforce_access_token="already",
        salesforce_instance_url="https://example.my.salesforce.com",
        user_email="alex.okonkwo@northline.example",
    )
    http = httpx.Client(transport=httpx.MockTransport(handler))
    crm = SalesforceCRM.from_settings(settings, http=http)
    crm.client.query("SELECT Id FROM Account")


def test_missing_salesforce_config_is_safe():
    with pytest.raises(ConfigError) as caught:
        SalesforceCRM.from_settings(Settings(crm_source="salesforce"))
    assert "not configured" in caught.value.safe_message


def test_account_query_escapes_a_quote_and_keeps_only_select():
    captured = []

    class Recording:
        currency = "GBP"
        truncated = False

        def query(self, soql):
            captured.append(soql)
            return QueryResult([], False)

    crm = SalesforceCRM(Recording(), "alex.okonkwo@northline.example")
    start = datetime(2026, 6, 15, 9, 0, tzinfo=ZoneInfo("Europe/London"))
    meeting = Event(
        id="m",
        title="O'Hara Logistics review",
        start=start,
        end=start,
        attendees=("a@ohara.example",),
        calendar_name="Alex",
    )
    crm.accounts_for_meetings([meeting])
    assert captured
    assert captured[0].startswith("SELECT ")
    assert "DELETE" not in captured[0].upper()
    assert r"O\'Hara" in captured[0]
