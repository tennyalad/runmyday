from runmyday.agent.runner import LLMResponse, ToolCall, run_agent
from runmyday.agent.tools import CRM_TOOL, READ_TOOLS
from runmyday.service import generate_briefing

READS = (*READ_TOOLS, CRM_TOOL)


class Scripted:
    def __init__(self, responses):
        self.responses = list(responses)
        self.seen = []

    def complete(self, *, system, tools, messages):
        self.seen.append({"system": system, "tools": tools, "messages": messages})
        return self.responses.pop(0)


def _reads():
    return LLMResponse(
        tool_calls=[ToolCall(id=f"call-{name}", name=name, arguments={}) for name in READS]
    )


def _submit(headline="A quiet Monday, with one clash to resolve."):
    return LLMResponse(
        tool_calls=[
            ToolCall(
                id="submit",
                name="submit_narrative",
                arguments={
                    "headline": headline,
                    "today": "The diary is above.",
                    "coming_up": "A few things later in the week.",
                    "waiting": "A handful of people are waiting.",
                    "deadlines": "The dated asks are listed.",
                    "crm": "The book of business is below.",
                },
            )
        ]
    )


def test_claude_wording_cannot_change_the_rows(bundle, briefing):
    model = Scripted([_reads(), _submit()])
    updated = run_agent(bundle, briefing, model, model="claude-sonnet-5-5")
    assert updated.composer == "claude"
    assert updated.headline == "A quiet Monday, with one clash to resolve."
    assert [item.event_id for item in updated.today] == [item.event_id for item in briefing.today]
    assert [item.id for item in updated.crm.stale] == [item.id for item in briefing.crm.stale]
    assert "rows come from the sources" in updated.composer_note
    tool_names = [tool["name"] for tool in model.seen[0]["tools"]]
    assert "submit_narrative" in tool_names
    assert all(
        "send" not in name and "update" not in name and "delete" not in name for name in tool_names
    )


def test_an_early_submit_is_rejected_until_the_sources_are_read(bundle, briefing):
    model = Scripted(
        [
            _submit("Invented meeting with Initech"),
            _reads(),
            _submit("Read first, then write."),
        ]
    )
    updated = run_agent(bundle, briefing, model, model="claude-sonnet-5-5")
    assert updated.headline == "Read first, then write."
    assert "Initech" not in updated.model_dump_json()
    assert [item.event_id for item in updated.today] == [item.event_id for item in briefing.today]


def test_a_failed_model_call_keeps_the_briefing_and_hides_the_message(bundle, briefing):
    class Boom:
        def complete(self, **kwargs):
            raise RuntimeError("api_key=secret")

    updated = run_agent(bundle, briefing, Boom(), model="claude-sonnet-5-5")
    assert updated.composer == "deterministic"
    assert updated.today
    assert "RuntimeError" in updated.composer_note
    assert "secret" not in updated.composer_note


def test_no_api_key_uses_the_deterministic_briefing(settings, clock):
    briefing = generate_briefing(settings, clock)
    assert briefing.composer == "deterministic"
    assert briefing.model is None
    assert briefing.today
