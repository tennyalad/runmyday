from runmyday.agent.runner import LLM, AnthropicLLM, run_agent
from runmyday.briefing.compose import compose
from runmyday.clock import Clock
from runmyday.config import Settings, reveal
from runmyday.models import Briefing
from runmyday.registry import build_bundle


def generate_briefing(
    settings: Settings,
    clock: Clock | None = None,
    llm: LLM | None = None,
) -> Briefing:
    bundle = build_bundle(settings, clock)
    briefing = compose(bundle)
    key = reveal(settings.anthropic_api_key)
    if llm is None and key:
        llm = AnthropicLLM(key, settings.anthropic_model)
    if llm is None:
        return briefing
    return run_agent(bundle, briefing, llm, model=settings.anthropic_model)
