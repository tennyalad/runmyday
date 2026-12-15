from datetime import date, datetime

from runmyday.crm.base import AccountMatch
from runmyday.domain import Account, Event, Opportunity
from runmyday.matching import best_account, days_quiet, email_domain


class DemoCRM:
    """The fictional Northline book of business. Read-only, like every other CRM."""

    detail = "Sample CRM"

    def __init__(
        self,
        accounts: list[Account],
        opportunities: list[Opportunity],
        user_email: str,
    ) -> None:
        self._accounts = accounts
        self._opportunities = opportunities
        self._user_domain = email_domain(user_email)

    def accounts_for_meetings(self, meetings: list[Event]) -> list[AccountMatch]:
        matches: list[AccountMatch] = []
        for meeting in meetings:
            account = best_account(self._accounts, meeting, self._user_domain)
            opportunities: tuple[Opportunity, ...] = ()
            if account is not None:
                opportunities = tuple(
                    opportunity
                    for opportunity in self._opportunities
                    if opportunity.account_id == account.id and not opportunity.is_closed
                )
            matches.append(AccountMatch(meeting, account, opportunities))
        return matches

    def stale_opportunities(self, *, as_of: datetime, stale_days: int) -> list[Opportunity]:
        stale = [
            opportunity
            for opportunity in self._opportunities
            if not opportunity.is_closed
            and days_quiet(opportunity.last_modified, as_of) >= stale_days
        ]
        return sorted(stale, key=lambda opportunity: opportunity.last_modified)

    def pipeline(self, *, month_start: date, month_end: date) -> list[Opportunity]:
        rows = [
            opportunity
            for opportunity in self._opportunities
            if not opportunity.is_closed and month_start <= opportunity.close_date <= month_end
        ]
        return sorted(
            rows, key=lambda opportunity: (opportunity.close_date, -(opportunity.amount or 0))
        )
