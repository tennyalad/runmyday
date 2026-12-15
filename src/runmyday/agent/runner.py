"""Claude tool-use loop.

The model may write the headline and the section sentences. It cannot change
the rows. If it does not read the tools, or the call fails, the deterministic
wording is kept and the page still renders.
"""

import logging
from dataclasses import dataclass

from runmyday.agent.prompts import SYSTEM_PROMPT, user_prompt
from runmyday.agent.tools import SUBMIT_TOOL, ToolContext, dump, tool_schemas
from runmyday.briefing.wording import claude_note
from runmyday.bundle import Bundle
from runmyday.models import Briefing, Narrative

logger = logging.getLogger(__name__)

_MAX_ROUNDS = 8
_MAX_CHARS = 800


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    tool_calls: list[ToolCall]
    text: str = ""


class LLM:
    def complete(self, *, system: str, tools: list[dict], messages: list[dict]) -> LLMResponse:
        raise NotImplementedError


class AnthropicLLM(LLM):
    def __init__(self, api_key: str, model: str) -> None:
        import anthropic

        self.model = model
        self._client = anthropic.Anthropic(api_key=api_key)

    def complete(self, *, system: str, tools: list[dict], messages: list[dict]) -> LLMResponse:
        response = self._client.messages.create(
            model=self.model,
            max_tokens=1500,
            system=system,
            tools=tools,
            messages=messages,
        )
        calls: list[ToolCall] = []
        texts: list[str] = []
        for block in response.content:
            if block.type == "tool_use":
                calls.append(ToolCall(id=block.id, name=block.name, arguments=dict(block.input)))
            elif block.type == "text":
                texts.append(block.text)
        return LLMResponse(tool_calls=calls, text="\n".join(texts))


def run_agent(bundle: Bundle, briefing: Briefing, llm: LLM, *, model: str) -> Briefing:
    context = ToolContext(bundle)
    crm_enabled = bundle.settings.crm_source != "off"
    tools = tool_schemas(crm_enabled)
    messages: list[dict] = [
        {
            "role": "user",
            "content": user_prompt(
                date_label=briefing.date_label,
                user_name=bundle.settings.user_name,
                crm_enabled=crm_enabled,
            ),
        }
    ]
    try:
        for _ in range(_MAX_ROUNDS):
            response = llm.complete(system=SYSTEM_PROMPT, tools=tools, messages=messages)
            if not response.tool_calls:
                break
            assistant: list[dict] = []
            results: list[dict] = []
            if response.text:
                assistant.append({"type": "text", "text": response.text})
            for call in response.tool_calls:
                assistant.append(
                    {
                        "type": "tool_use",
                        "id": call.id,
                        "name": call.name,
                        "input": call.arguments,
                    }
                )
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": call.id,
                        "content": dump(context.dispatch(call.name, call.arguments)),
                    }
                )
            messages.append({"role": "assistant", "content": assistant})
            messages.append({"role": "user", "content": results})
            if context.submitted is not None:
                return _apply(briefing, context.submitted, model)
    except Exception as exc:
        logger.warning("Claude call failed: %s", exc.__class__.__name__)
        note = (
            f"Claude could not be reached ({exc.__class__.__name__}), "
            "so this wording was assembled from the sources."
        )
        return briefing.model_copy(update={"composer_note": note})
    if SUBMIT_TOOL not in context.called:
        note = "Claude did not return wording, so this briefing keeps the source wording."
        return briefing.model_copy(update={"composer_note": note})
    return briefing


def _apply(briefing: Briefing, submitted: dict, model: str) -> Briefing:
    accepted = False

    def take(value: object, fallback: str) -> str:
        nonlocal accepted
        if not isinstance(value, str):
            return fallback
        text = value.strip()
        if not text or len(text) > _MAX_CHARS or "```" in text:
            return fallback
        accepted = True
        return text

    crm_text = briefing.narrative.crm
    if briefing.crm is not None:
        crm_text = take(submitted.get("crm"), briefing.narrative.crm)
    narrative = Narrative(
        today=take(submitted.get("today"), briefing.narrative.today),
        coming_up=take(submitted.get("coming_up"), briefing.narrative.coming_up),
        waiting=take(submitted.get("waiting"), briefing.narrative.waiting),
        deadlines=take(submitted.get("deadlines"), briefing.narrative.deadlines),
        crm=crm_text,
    )
    headline = take(submitted.get("headline"), briefing.headline)
    if not accepted:
        return briefing.model_copy(
            update={
                "composer_note": (
                    "Claude's wording could not be used, so this briefing keeps the source wording."
                )
            }
        )
    return briefing.model_copy(
        update={
            "headline": headline,
            "narrative": narrative,
            "composer": "claude",
            "model": model,
            "composer_note": claude_note(model),
        }
    )
