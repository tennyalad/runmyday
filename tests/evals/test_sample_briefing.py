"""The briefing contract for the fictional Northline day.

These checks run without an API key. They compare the composed briefing with
the sample catalogue: nothing is invented, duplicates are not clashes, the
stale book is exact, and every row cites a real record.
"""

from runmyday.sample.catalogue import catalogue_ids

TODAY = [
    "evt_standup",
    "evt_pembroke",
    "evt_bramble",
    "evt_calder",
    "evt_ivy",
    "evt_dunwich",
    "evt_sable",
    "evt_focus",
]
COMING_UP = ["evt_quay", "evt_allhands", "evt_pembroke_steer"]
WAITING = ["thr_jordan", "thr_finance", "thr_priya", "thr_samir", "thr_marcus"]
DEADLINES = ["ask_cert", "ask_erp", "ask_expenses", "ask_quote", "ask_security"]
STALE = ["opp_hale", "opp_quay", "opp_dunwich"]
PIPELINE = ["opp_ivy", "opp_pembroke"]
PREPS = ["evt_pembroke", "evt_bramble", "evt_calder", "evt_ivy", "evt_dunwich", "evt_sable"]


def test_no_invented_events(briefing):
    known = catalogue_ids()["calendar"]
    today_ids = [item.event_id for item in briefing.today]
    coming_ids = [item.event_id for item in briefing.coming_up]
    assert today_ids == TODAY
    assert coming_ids == COMING_UP
    assert set(today_ids + coming_ids) <= known
    assert "evt_pembroke_team" not in today_ids
    assert "evt_lunch" not in coming_ids
    assert "evt_focus_later" not in coming_ids


def test_duplicate_is_not_called_a_clash(briefing):
    pembroke = next(item for item in briefing.today if item.event_id == "evt_pembroke")
    assert pembroke.flags == ["duplicate"]
    assert pembroke.also_recorded_as == ["evt_pembroke_team"]
    assert pembroke.clashes_with == []
    assert "evt_pembroke_team" not in pembroke.clashes_with
    assert any(citation.id == "evt_pembroke_team" for citation in pembroke.citations)
    assert "recorded twice" in " ".join(pembroke.notes)


def test_real_clash_is_flagged(briefing):
    bramble = next(item for item in briefing.today if item.event_id == "evt_bramble")
    calder = next(item for item in briefing.today if item.event_id == "evt_calder")
    assert bramble.flags == ["clash"]
    assert calder.flags == ["clash"]
    assert bramble.clashes_with == ["evt_calder"]
    assert calder.clashes_with == ["evt_bramble"]
    assert bramble.start_label == "11:00"
    assert calder.start_label == "11:30"


def test_people_waiting_excludes_noise(briefing):
    assert [item.thread_id for item in briefing.waiting] == WAITING
    subjects = " ".join(item.subject for item in briefing.waiting)
    assert "Northline Weekly" not in subjects
    assert "Check-in agenda" not in subjects


def test_deadlines_are_the_dated_asks_soonest_first(briefing):
    assert [item.ask_id for item in briefing.deadlines] == DEADLINES
    assert briefing.deadlines[0].overdue is True
    assert briefing.deadlines[0].due_label.startswith("Overdue")
    assert briefing.deadlines[1].due_label == "Due today"


def test_stale_opportunities_include_the_boundary_and_exclude_the_fresh(briefing):
    assert [item.id for item in briefing.crm.stale] == STALE
    assert all(item.quiet for item in briefing.crm.stale)
    stale_ids = {item.id for item in briefing.crm.stale}
    assert "opp_bramble" not in stale_ids
    assert "opp_closed" not in stale_ids


def test_pipeline_is_this_months_open_deals(briefing):
    assert [item.id for item in briefing.crm.pipeline] == PIPELINE
    assert "opp_closed" not in {item.id for item in briefing.crm.pipeline}
    assert all(not item.quiet for item in briefing.crm.pipeline)


def test_meetings_match_accounts_without_inventing_one(briefing):
    assert [item.event_id for item in briefing.crm.meetings] == PREPS
    pembroke = briefing.crm.meetings[0]
    assert pembroke.account_id == "acc_pembroke"
    assert [item.id for item in pembroke.opportunities] == ["opp_pembroke"]
    sable = next(item for item in briefing.crm.meetings if item.event_id == "evt_sable")
    assert sable.account_id is None
    assert sable.gap == "No account matched this meeting."
    assert sable.opportunities == []
    dunwich = next(item for item in briefing.crm.meetings if item.event_id == "evt_dunwich")
    assert dunwich.opportunities[0].quiet is True


def test_every_item_is_traceable(briefing):
    known = catalogue_ids()
    seen = False
    for citation in _citations(briefing):
        seen = True
        assert citation.id in known[citation.source]
    assert seen


def test_sample_data_is_labelled(briefing):
    assert briefing.sample_data is True
    assert "fictional" in briefing.sample_notice
    assert briefing.composer == "deterministic"
    assert "Read only" in briefing.assistant_note
    assert {source.status for source in briefing.sources} == {"ok"}
    assert "Eight events today" in briefing.headline
    assert "one recorded twice" in briefing.headline
    assert "two overlapping" in briefing.headline


def _citations(briefing):
    for item in briefing.today + briefing.coming_up:
        assert item.citations
        yield from item.citations
    for item in briefing.waiting:
        assert item.citations
        yield from item.citations
    for item in briefing.deadlines:
        assert item.citations
        yield from item.citations
    for meeting in briefing.crm.meetings:
        assert meeting.citations
        yield from meeting.citations
        for opportunity in meeting.opportunities:
            assert opportunity.citations
            yield from opportunity.citations
    for opportunity in briefing.crm.stale + briefing.crm.pipeline:
        assert opportunity.citations
        yield from opportunity.citations
