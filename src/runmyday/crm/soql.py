"""A guard for Salesforce Object Query Language.

The MCP tools and the in-app client both pass through here. A write is rejected
before any network call, including when Salesforce is not configured.
"""

import re
from datetime import UTC, date, datetime

from runmyday.errors import SoqlRejected

_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|upsert|merge|undelete|create|drop|alter|truncate)\b",
    re.IGNORECASE,
)
_STRING = re.compile(r"'(?:\\'|[^'])*'")
_LIMIT = re.compile(r"(?is)\blimit\s+\d+\s*$")


def assert_read_only_soql(query: str, *, default_limit: int = 200) -> str:
    text = query.strip()
    if not text:
        raise SoqlRejected("The query is empty.")
    if text.endswith(";"):
        text = text[:-1].strip()
    if ";" in text:
        raise SoqlRejected("Only a single statement is allowed.")
    if "/*" in text or "--" in text:
        raise SoqlRejected("Comments are not allowed.")
    if not re.match(r"(?is)^select\b", text):
        raise SoqlRejected("Only SELECT queries are allowed.")
    if _FORBIDDEN.search(_STRING.sub("''", text)):
        raise SoqlRejected("The statement is not read-only.")
    if not _LIMIT.search(text):
        text = f"{text} LIMIT {default_limit}"
    return text


def soql_literal(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def soql_like_contains(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\").replace("'", "\\'").replace("%", "\\%").replace("_", "\\_")
    )
    return f"'%{escaped}%'"


def soql_date(value: date) -> str:
    return value.isoformat()


def soql_datetime(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
