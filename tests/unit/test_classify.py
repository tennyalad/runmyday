from datetime import datetime
from zoneinfo import ZoneInfo

from runmyday.briefing.classify import classify
from runmyday.domain import Event

TZ = ZoneInfo("Europe/London")


def _event(event_id, title, start, end, calendar="Alex Okonkwo", all_day=False):
    return Event(
        id=event_id,
        title=title,
        start=start,
        end=end,
        attendees=(),
        calendar_name=calendar,
        all_day=all_day,
    )


def _at(hour, minute, day=15):
    return datetime(2026, 6, day, hour, minute, tzinfo=TZ)


def test_back_to_back_is_not_a_clash():
    items = classify(
        [
            _event("a", "Stand-up", _at(9, 0), _at(9, 30)),
            _event("b", "Customer call", _at(9, 30), _at(10, 0)),
        ],
        user_name="Alex Okonkwo",
    )
    assert [item.flags for item in items] == [(), ()]


def test_one_minute_overlap_is_a_clash():
    items = classify(
        [
            _event("a", "First", _at(9, 0), _at(9, 30)),
            _event("b", "Second", _at(9, 29), _at(10, 0)),
        ],
        user_name="Alex Okonkwo",
    )
    assert items[0].clashes_with == ("b",)
    assert items[1].clashes_with == ("a",)
    assert "clash" in items[0].flags
    assert "duplicate" not in items[0].flags


def test_same_title_and_start_is_a_duplicate_not_a_clash():
    items = classify(
        [
            _event("own", "QBR", _at(9, 30), _at(10, 30), calendar="Alex Okonkwo"),
            _event("team", "QBR", _at(9, 30), _at(10, 30), calendar="Sales team"),
        ],
        user_name="Alex Okonkwo",
    )
    assert len(items) == 1
    assert items[0].event.id == "own"
    assert items[0].flags == ("duplicate",)
    assert items[0].also_recorded_as == ("team",)
    assert items[0].clashes_with == ()


def test_same_title_at_different_times_can_clash():
    items = classify(
        [
            _event("a", "Stand-up", _at(9, 0), _at(9, 30)),
            _event("b", "Stand-up", _at(9, 15), _at(9, 45)),
        ],
        user_name="Alex Okonkwo",
    )
    assert len(items) == 2
    assert all("duplicate" not in item.flags for item in items)
    assert all("clash" in item.flags for item in items)


def test_three_copies_collapse_to_the_persons_calendar():
    items = classify(
        [
            _event("c", "QBR", _at(9, 0), _at(10, 0), calendar="Archive"),
            _event("a", "QBR", _at(9, 0), _at(10, 0), calendar="Alex Okonkwo"),
            _event("b", "QBR", _at(9, 0), _at(10, 0), calendar="Sales team"),
        ],
        user_name="Alex Okonkwo",
    )
    assert [item.event.id for item in items] == ["a"]
    assert items[0].also_recorded_as == ("b", "c")


def test_whitespace_does_not_make_a_second_meeting():
    items = classify(
        [
            _event("a", "QBR", _at(9, 0), _at(10, 0)),
            _event("b", "  QBR  ", _at(9, 0), _at(10, 0), calendar="Sales team"),
        ],
        user_name="Alex Okonkwo",
    )
    assert len(items) == 1
    assert items[0].flags == ("duplicate",)


def test_all_day_does_not_clash_with_a_timed_meeting():
    items = classify(
        [
            _event("day", "Away", _at(0, 0), _at(0, 0), all_day=True),
            _event("meet", "Customer call", _at(9, 0), _at(10, 0)),
        ],
        user_name="Alex Okonkwo",
    )
    assert all(item.clashes_with == () for item in items)


def test_duplicate_can_still_clash_with_a_different_meeting():
    items = classify(
        [
            _event("a", "QBR", _at(9, 0), _at(10, 0)),
            _event("a2", "QBR", _at(9, 0), _at(10, 0), calendar="Sales team"),
            _event("b", "Other", _at(9, 30), _at(10, 30)),
        ],
        user_name="Alex Okonkwo",
    )
    assert [item.event.id for item in items] == ["a", "b"]
    qbr, other = items
    assert "duplicate" in qbr.flags and "clash" in qbr.flags
    assert qbr.clashes_with == ("b",)
    assert "a2" not in qbr.clashes_with
    assert other.flags == ("clash",)
