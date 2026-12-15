from zoneinfo import ZoneInfo

from runmyday.bundle import Bundle
from runmyday.clock import Clock, SystemClock
from runmyday.config import Settings
from runmyday.crm.demo import DemoCRM
from runmyday.crm.salesforce import SalesforceCRM
from runmyday.errors import RunMyDayError
from runmyday.sample.catalogue import materialise
from runmyday.sources.demo import DemoCalendar, DemoEmail
from runmyday.sources.gmail import GmailSource
from runmyday.sources.google_calendar import GoogleCalendarSource


def build_bundle(settings: Settings, clock: Clock | None = None) -> Bundle:
    tz = ZoneInfo(settings.timezone)
    active = clock or SystemClock(tz)
    now = active.now().astimezone(tz)
    world = materialise(now.date(), tz, now=now)

    if settings.calendar_source == "demo":
        calendar = DemoCalendar(list(world.events))
    else:
        calendar = GoogleCalendarSource(settings)

    if settings.email_source == "demo":
        email = DemoEmail(list(world.threads), list(world.asks))
    else:
        email = GmailSource(settings)

    crm = None
    crm_error = None
    if settings.crm_source == "demo":
        crm = DemoCRM(list(world.accounts), list(world.opportunities), settings.user_email)
    elif settings.crm_source == "salesforce":
        try:
            crm = SalesforceCRM.from_settings(settings)
        except RunMyDayError as exc:
            crm_error = exc.safe_message
    return Bundle(
        settings=settings,
        now=now,
        today=now.date(),
        tz=tz,
        calendar=calendar,
        email=email,
        crm=crm,
        crm_error=crm_error,
    )
