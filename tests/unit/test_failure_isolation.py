from runmyday.briefing.compose import compose


class BoomCalendar:
    detail = "Boom"

    def events_between(self, start, end):
        raise RuntimeError("token=super-secret")


def test_a_failing_calendar_does_not_drop_email_or_crm(bundle):
    bundle.calendar = BoomCalendar()
    briefing = compose(bundle)
    calendar = next(source for source in briefing.sources if source.id == "calendar")
    assert calendar.status == "failed"
    assert calendar.detail == "RuntimeError"
    assert "super-secret" not in calendar.detail
    assert briefing.waiting
    assert briefing.crm is not None
    assert briefing.crm.stale
    dumped = briefing.model_dump_json()
    assert "super-secret" not in dumped


def test_one_crm_query_can_fail_on_its_own(bundle):
    def boom(*, as_of, stale_days):
        raise RuntimeError("org-secret")

    bundle.crm.stale_opportunities = boom
    briefing = compose(bundle)
    crm = next(source for source in briefing.sources if source.id == "crm")
    assert crm.status == "degraded"
    assert briefing.today
    assert briefing.crm.pipeline
    assert briefing.crm.stale == []
    assert briefing.crm.meetings
    assert "org-secret" not in briefing.model_dump_json()


def test_crm_can_be_turned_off_without_losing_the_day(bundle):
    bundle.settings.crm_source = "off"
    briefing = compose(bundle)
    assert briefing.crm is None
    crm = next(source for source in briefing.sources if source.id == "crm")
    assert crm.status == "off"
    assert briefing.today


def test_a_missing_crm_is_a_failed_source_not_an_empty_book(bundle):
    bundle.crm = None
    bundle.crm_error = "Salesforce is not configured."
    briefing = compose(bundle)
    assert briefing.today
    assert briefing.crm is not None
    assert briefing.crm.status == "failed"
    assert briefing.crm.stale == []
    assert "Salesforce is not configured." in briefing.crm.warnings[0]
