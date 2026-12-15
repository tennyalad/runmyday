"""Structural check of a real Claude call. Skipped unless a key is set.

The rows are still produced by the composer. This eval checks that a live
model call leaves those rows untouched and actually returns wording.
"""

import os

import pytest

from runmyday.briefing.compose import compose
from runmyday.config import Settings
from runmyday.registry import build_bundle
from runmyday.service import generate_briefing


@pytest.mark.skipif(not os.environ.get("ANTHROPIC_API_KEY"), reason="ANTHROPIC_API_KEY not set")
def test_live_wording_keeps_the_sample_rows(clock):
    settings = Settings(
        calendar_source="demo",
        email_source="demo",
        crm_source="demo",
        anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
        timezone="Europe/London",
        user_name="Alex Okonkwo",
        user_email="alex.okonkwo@northline.example",
        stale_days=21,
        coming_up_days=4,
    )
    expected = compose(build_bundle(settings, clock))
    briefing = None
    for _ in range(2):
        briefing = generate_briefing(settings, clock)
        if briefing.composer == "claude":
            break
    assert briefing is not None
    assert briefing.composer == "claude"
    assert [item.event_id for item in briefing.today] == [item.event_id for item in expected.today]
    assert [item.flags for item in briefing.today] == [item.flags for item in expected.today]
    assert [item.id for item in briefing.crm.stale] == [item.id for item in expected.crm.stale]
    assert [item.id for item in briefing.crm.pipeline] == [
        item.id for item in expected.crm.pipeline
    ]
    assert briefing.headline.strip()
