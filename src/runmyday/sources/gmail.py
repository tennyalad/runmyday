import logging
from datetime import UTC, date, datetime
from email.utils import parseaddr

from runmyday.config import Settings
from runmyday.domain import DatedAsk, EmailThread
from runmyday.errors import RunMyDayError, SourceError
from runmyday.sources.dates import extract_due_date
from runmyday.sources.google_oauth import load_credentials

logger = logging.getLogger(__name__)

_MAX_THREADS = 15


class GmailSource:
    """Read inbox threads. The latest message decides who is waiting. Never sends."""

    detail = "Gmail"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._credentials = None
        self._cache: dict[date, list[EmailThread]] = {}

    def threads_awaiting_reply(self, *, since: datetime) -> list[EmailThread]:
        threads = self._load(since)
        user = self._settings.user_email.casefold()
        waiting = [
            thread
            for thread in threads
            if thread.awaiting_reply and thread.sender_email.casefold() != user
        ]
        return sorted(waiting, key=lambda thread: thread.received, reverse=True)

    def dated_asks(self, *, since: datetime, today: date) -> list[DatedAsk]:
        asks: list[DatedAsk] = []
        for thread in self.threads_awaiting_reply(since=since):
            due = extract_due_date(f"{thread.subject}\n{thread.snippet}", today)
            if due is None:
                continue
            asks.append(
                DatedAsk(
                    id=f"ask:{thread.id}",
                    thread_id=thread.id,
                    summary=thread.subject,
                    due=due,
                    requester=thread.sender_name,
                )
            )
        return asks

    def _load(self, since: datetime) -> list[EmailThread]:
        key = since.date()
        if key in self._cache:
            return self._cache[key]
        from googleapiclient.discovery import build

        try:
            credentials = self._credentials or load_credentials(self._settings)
            self._credentials = credentials
            service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
            listing = (
                service.users()
                .messages()
                .list(
                    userId="me",
                    q=(
                        f"in:inbox after:{since.date().isoformat()} "
                        "-category:promotions -category:social"
                    ),
                    maxResults=_MAX_THREADS,
                )
                .execute()
            )
            thread_ids: list[str] = []
            for item in listing.get("messages", []):
                thread_id = item.get("threadId")
                if thread_id and thread_id not in thread_ids:
                    thread_ids.append(thread_id)
            threads: list[EmailThread] = []
            user = self._settings.user_email.casefold()
            for thread_id in thread_ids[:_MAX_THREADS]:
                thread = _thread(service, thread_id, user)
                if thread is not None:
                    threads.append(thread)
        except RunMyDayError:
            raise
        except Exception as exc:
            logger.warning("Gmail request failed: %s", exc.__class__.__name__)
            raise SourceError("Gmail could not be read.") from exc
        self._cache[key] = threads
        return threads


def _thread(service, thread_id: str, user: str) -> EmailThread | None:
    payload = (
        service.users()
        .threads()
        .get(
            userId="me",
            id=thread_id,
            format="metadata",
            metadataHeaders=["From", "Subject", "Date"],
        )
        .execute()
    )
    messages = payload.get("messages") or []
    if not messages:
        return None
    last = messages[-1]
    sender_name, sender_email = parseaddr(_header(last, "From"))
    sender_email = sender_email or ""
    received = _received(last)
    subject = _header(last, "Subject") or "(no subject)"
    return EmailThread(
        id=thread_id,
        subject=subject,
        sender_name=sender_name or sender_email or "Unknown sender",
        sender_email=sender_email,
        received=received,
        snippet=last.get("snippet") or "",
        awaiting_reply=bool(sender_email) and sender_email.casefold() != user,
    )


def _header(message: dict, name: str) -> str:
    for header in message.get("payload", {}).get("headers", []):
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""


def _received(message: dict) -> datetime:
    raw = message.get("internalDate")
    if raw:
        return datetime.fromtimestamp(int(raw) / 1000, tz=UTC)
    return datetime.now(UTC)
