from datetime import datetime
from zoneinfo import ZoneInfo

from runmyday.domain import Account, Event
from runmyday.matching import account_matches, days_quiet, stale_cutoff

TZ = ZoneInfo("Europe/London")


def _event(title, attendees):
    start = datetime(2026, 6, 15, 9, 0, tzinfo=TZ)
    return Event(
        id="e",
        title=title,
        start=start,
        end=start,
        attendees=attendees,
        calendar_name="Alex Okonkwo",
    )


def test_a_shared_word_is_not_an_account_match():
    account = Account(
        "acc_bramble", "Bramble Health", "Healthcare", "Manchester", "bramble.example"
    )
    event = _event("Focus: write the Bramble security answers", ("alex.okonkwo@northline.example",))
    assert account_matches(account, event, "northline.example") is False


def test_full_name_and_attendee_domain_match():
    account = Account(
        "acc_dunwich", "Dunwich Marine", "Manufacturing", "Hull", "dunwichmarine.example"
    )
    by_name = _event("Dunwich Marine check-in", ("alex.okonkwo@northline.example",))
    by_domain = _event("Check-in", ("helen.crowe@dunwichmarine.example",))
    assert account_matches(account, by_name, "northline.example") is True
    assert account_matches(account, by_domain, "northline.example") is True


def test_empty_account_name_does_not_match_everything():
    account = Account("acc", "", "", "", "")
    event = _event("Anything", ("alex.okonkwo@northline.example",))
    assert account_matches(account, event, "northline.example") is False


def test_quiet_boundary_uses_local_dates():
    as_of = datetime(2026, 6, 15, 7, 30, tzinfo=TZ)
    quiet_enough = datetime(2026, 5, 25, 9, 0, tzinfo=TZ)
    still_fresh = datetime(2026, 5, 26, 9, 0, tzinfo=TZ)
    assert days_quiet(quiet_enough, as_of) == 21
    assert days_quiet(still_fresh, as_of) == 20
    cutoff = stale_cutoff(as_of, 21)
    assert quiet_enough < cutoff
    assert still_fresh >= cutoff
