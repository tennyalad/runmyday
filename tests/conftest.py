from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from runmyday.briefing.compose import compose
from runmyday.clock import FixedClock
from runmyday.config import Settings
from runmyday.registry import build_bundle

LONDON = ZoneInfo("Europe/London")


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(datetime(2026, 6, 15, 7, 30, tzinfo=LONDON))


@pytest.fixture
def settings() -> Settings:
    return Settings(
        calendar_source="demo",
        email_source="demo",
        crm_source="demo",
        anthropic_api_key=None,
        anthropic_model="claude-sonnet-5-5",
        host="127.0.0.1",
        port=8000,
        timezone="Europe/London",
        user_name="Alex Okonkwo",
        user_email="alex.okonkwo@northline.example",
        stale_days=21,
        coming_up_days=4,
    )


@pytest.fixture
def bundle(settings, clock):
    return build_bundle(settings, clock)


@pytest.fixture
def briefing(bundle):
    return compose(bundle)
