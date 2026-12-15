from datetime import date, datetime
from typing import Protocol

from runmyday.domain import Account, Event, Opportunity


class AccountMatch:
    def __init__(
        self,
        meeting: Event,
        account: Account | None,
        opportunities: tuple[Opportunity, ...],
    ) -> None:
        self.meeting = meeting
        self.account = account
        self.opportunities = opportunities


class CRMSource(Protocol):
    """Read-only account context. There is no method that writes."""

    detail: str

    def accounts_for_meetings(self, meetings: list[Event]) -> list[AccountMatch]:
        """Accounts and open opportunities that match today's meetings."""

    def stale_opportunities(self, *, as_of: datetime, stale_days: int) -> list[Opportunity]:
        """Open opportunities last updated at least ``stale_days`` ago."""

    def pipeline(self, *, month_start: date, month_end: date) -> list[Opportunity]:
        """Open opportunities whose close date falls in the month."""
