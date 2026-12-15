import re
from datetime import datetime, time, timedelta

from runmyday.domain import Account, Event

_TITLE_WORDS = re.compile(r"[A-Za-z][A-Za-z'&-]{3,}")
STOPWORDS = frozenset(
    {
        "about",
        "agenda",
        "answers",
        "check",
        "committee",
        "discovery",
        "focus",
        "internal",
        "intro",
        "meeting",
        "monthly",
        "pipeline",
        "proposal",
        "quarterly",
        "renewal",
        "review",
        "security",
        "stand",
        "standup",
        "steering",
        "today",
        "walkthrough",
        "weekly",
        "with",
        "write",
    }
)


def email_domain(address: str) -> str:
    if "@" not in address:
        return ""
    return address.split("@", 1)[1].casefold()


def external_domains(event: Event, user_domain: str) -> set[str]:
    domains: set[str] = set()
    for attendee in event.attendees:
        domain = email_domain(attendee)
        if domain and domain != user_domain:
            domains.add(domain)
    return domains


def website_domain(website: str) -> str:
    text = website.strip().casefold()
    text = re.sub(r"^https?://", "", text)
    text = text.split("/")[0]
    if text.startswith("www."):
        text = text[4:]
    return text


def account_matches(account: Account, event: Event, user_domain: str) -> bool:
    """Match a meeting to an account without guessing.

    The account name has to appear in the title, or an attendee's domain has to
    be the account's website. A shared word such as "Bramble" is not enough.
    """

    name = account.name.casefold().strip()
    if name and name in event.title.casefold():
        return True
    website = website_domain(account.website)
    if not website or website == user_domain:
        return False
    return website in external_domains(event, user_domain)


def best_account(accounts: list[Account], event: Event, user_domain: str) -> Account | None:
    matched = [account for account in accounts if account_matches(account, event, user_domain)]
    if not matched:
        return None
    return max(matched, key=lambda account: len(account.name))


def title_tokens(title: str) -> list[str]:
    tokens: list[str] = []
    seen: set[str] = set()
    for word in _TITLE_WORDS.findall(title):
        key = word.casefold()
        if key in STOPWORDS or key in seen:
            continue
        seen.add(key)
        tokens.append(word)
    return tokens[:8]


def days_quiet(last_modified: datetime, as_of: datetime) -> int:
    if last_modified.tzinfo is not None and as_of.tzinfo is not None:
        last_modified = last_modified.astimezone(as_of.tzinfo)
    return (as_of.date() - last_modified.date()).days


def stale_cutoff(as_of: datetime, stale_days: int) -> datetime:
    """Modifications strictly before this instant are at least ``stale_days`` old."""

    if stale_days < 1:
        raise ValueError("stale_days must be at least 1")
    cutoff_day = as_of.date() - timedelta(days=stale_days - 1)
    return datetime.combine(cutoff_day, time.min, tzinfo=as_of.tzinfo)
