import logging
from datetime import datetime, time
from zoneinfo import ZoneInfo

from runmyday.config import Settings
from runmyday.domain import Event
from runmyday.errors import RunMyDayError, SourceError
from runmyday.matching import email_domain
from runmyday.sources.google_oauth import load_credentials

logger = logging.getLogger(__name__)

_MAX_CALENDARS = 5


class GoogleCalendarSource:
    """Read events from the calendars selected in Google Calendar. Never writes."""

    detail = "Google Calendar"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._credentials = None

    def events_between(self, start: datetime, end: datetime) -> list[Event]:
        from googleapiclient.discovery import build

        try:
            credentials = self._credentials or load_credentials(self._settings)
            self._credentials = credentials
            service = build("calendar", "v3", credentials=credentials, cache_discovery=False)
            calendars = (
                service.calendarList().list(maxResults=_MAX_CALENDARS).execute().get("items", [])
            )
            collected: list[Event] = []
            seen: set[str] = set()
            tz = ZoneInfo(self._settings.timezone)
            for calendar in calendars:
                if calendar.get("selected") is False:
                    continue
                payload = (
                    service.events()
                    .list(
                        calendarId=calendar["id"],
                        timeMin=start.isoformat(),
                        timeMax=end.isoformat(),
                        singleEvents=True,
                        orderBy="startTime",
                        maxResults=50,
                    )
                    .execute()
                )
                name = calendar.get("summary") or "Calendar"
                for item in payload.get("items", []):
                    event = _convert(
                        item, calendar_name=name, tz=tz, user_email=self._settings.user_email
                    )
                    if event is None or event.id in seen:
                        continue
                    seen.add(event.id)
                    collected.append(event)
            return collected
        except RunMyDayError:
            raise
        except Exception as exc:
            logger.warning("Google Calendar request failed: %s", exc.__class__.__name__)
            raise SourceError("Google Calendar could not be read.") from exc


def _convert(
    item: dict,
    *,
    calendar_name: str,
    tz: ZoneInfo,
    user_email: str,
) -> Event | None:
    if item.get("status") == "cancelled":
        return None
    attendees_raw = item.get("attendees", [])
    for person in attendees_raw:
        if person.get("self") and person.get("responseStatus") == "declined":
            return None
    start_raw = item.get("start", {})
    end_raw = item.get("end", {})
    all_day = "date" in start_raw and "dateTime" not in start_raw
    if all_day:
        start = datetime.combine(_date(start_raw["date"]), time.min, tzinfo=tz)
        end = datetime.combine(_date(end_raw.get("date", start_raw["date"])), time.min, tzinfo=tz)
    else:
        if "dateTime" not in start_raw or "dateTime" not in end_raw:
            return None
        start = _parse(start_raw["dateTime"])
        end = _parse(end_raw["dateTime"])
    attendees = tuple(person["email"] for person in attendees_raw if person.get("email"))
    user_domain = email_domain(user_email)
    external = any(email_domain(address) not in {"", user_domain} for address in attendees)
    return Event(
        id=str(item.get("id") or start.isoformat()),
        title=item.get("summary") or "(untitled)",
        start=start,
        end=end,
        attendees=attendees,
        calendar_name=calendar_name,
        notable=external or all_day,
        location=item.get("location"),
        all_day=all_day,
    )


def _date(value: str):
    from datetime import date

    return date.fromisoformat(value)


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
