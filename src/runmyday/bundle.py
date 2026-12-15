from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from runmyday.config import Settings
from runmyday.crm.base import CRMSource
from runmyday.sources.protocols import CalendarSource, EmailSource


@dataclass
class Bundle:
    settings: Settings
    now: datetime
    today: date
    tz: ZoneInfo
    calendar: CalendarSource
    email: EmailSource
    crm: CRMSource | None
    crm_error: str | None = None
