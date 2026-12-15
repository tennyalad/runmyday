from runmyday.formatting import join_and, spell
from runmyday.models import CRMSection, Narrative, ScheduleItem

ASSISTANT_NOTE = "Read only. Nothing is sent, and the CRM is not updated."
DETERMINISTIC_NOTE = (
    "Wording assembled from the sources, without a model. "
    "Add an Anthropic API key if you want Claude to write it."
)
FALLBACK_NOTE = "Claude could not be used, so this wording was assembled from the sources."


def claude_note(model: str) -> str:
    return f"Wording by Claude ({model}). The rows come from the sources, not from the model."


def headline(today_items: list[ScheduleItem]) -> str:
    count = len(today_items)
    noun = "event" if count == 1 else "events"
    text = f"{spell(count).capitalize()} {noun} today"
    duplicates = [item for item in today_items if "duplicate" in item.flags]
    overlapping = {item.event_id for item in today_items if "clash" in item.flags}
    extras: list[str] = []
    if len(duplicates) == 1:
        extras.append("one recorded twice")
    elif duplicates:
        extras.append(f"{spell(len(duplicates))} recorded twice")
    if overlapping:
        extras.append(f"{spell(len(overlapping))} overlapping")
    if not extras:
        return text + "."
    return text + ", " + ", ".join(extras) + "."


def narrative_for(
    *,
    today_items: list[ScheduleItem],
    coming_up: list[ScheduleItem],
    waiting_count: int,
    waiting_name: str | None,
    deadlines_count: int,
    overdue_count: int,
    crm: CRMSection | None,
    stale_days: int,
    coming_up_days: int,
) -> Narrative:
    return Narrative(
        today=today_wording(today_items),
        coming_up=coming_up_wording(coming_up, coming_up_days),
        waiting=waiting_wording(waiting_count, waiting_name),
        deadlines=deadlines_wording(deadlines_count, overdue_count),
        crm=crm_wording(crm, stale_days),
    )


def today_wording(items: list[ScheduleItem]) -> str:
    count = len(items)
    noun = "event" if count == 1 else "events"
    sentences = [f"{spell(count).capitalize()} {noun} today, in time order."]
    duplicates = [item for item in items if "duplicate" in item.flags]
    if duplicates:
        names = join_and([item.title for item in duplicates])
        verb = "is" if len(duplicates) == 1 else "are"
        sentences.append(
            f"{names} {verb} recorded more than once — the same meeting, not a second booking."
        )
    pairs = clash_pairs(items)
    if pairs:
        described = [f"{left.title} overlaps {right.title}" for left, right in pairs]
        sentences.append(join_and(described) + ".")
    return " ".join(sentences)


def clash_pairs(items: list[ScheduleItem]) -> list[tuple[ScheduleItem, ScheduleItem]]:
    by_id = {item.event_id: item for item in items}
    seen: set[tuple[str, str]] = set()
    pairs: list[tuple[ScheduleItem, ScheduleItem]] = []
    for item in items:
        for other_id in item.clashes_with:
            key = tuple(sorted((item.event_id, other_id)))
            if key in seen or other_id not in by_id:
                continue
            seen.add((key[0], key[1]))
            left, right = by_id[key[0]], by_id[key[1]]
            if left.start_label > right.start_label:
                left, right = right, left
            pairs.append((left, right))
    return pairs


def coming_up_wording(items: list[ScheduleItem], days: int) -> str:
    span = spell(days)
    if not items:
        return f"Nothing notable in the next {span} days."
    noun = "event" if len(items) == 1 else "events"
    first = items[0]
    when = "tomorrow" if first.day_label == "Tomorrow" else first.day_label
    return (
        f"{spell(len(items)).capitalize()} notable {noun} in the next {span} days. "
        f"Next is {first.title}, {when} at {first.start_label}."
    )


def waiting_wording(count: int, name: str | None) -> str:
    if count == 0:
        return "Nobody is waiting on a reply."
    if count == 1 and name:
        return f"{name} is waiting on a reply."
    return f"{spell(count).capitalize()} people are waiting on a reply."


def deadlines_wording(count: int, overdue: int) -> str:
    if count == 0:
        return "No dated asks in the mailbox."
    noun = "ask" if count == 1 else "asks"
    text = f"{spell(count).capitalize()} dated {noun}, soonest first."
    if overdue == 1:
        text += " One is overdue."
    elif overdue:
        text += f" {spell(overdue).capitalize()} are overdue."
    return text


def crm_wording(section: CRMSection | None, stale_days: int) -> str:
    if section is None:
        return ""
    if section.status == "failed":
        return "The CRM could not be read. The rest of the briefing stands without it."
    matched = sum(1 for meeting in section.meetings if meeting.account_id)
    gaps = len(section.meetings) - matched
    sentences: list[str] = []
    if matched == 1:
        sentences.append("One meeting matches an account.")
    elif matched:
        sentences.append(f"{spell(matched).capitalize()} meetings match an account.")
    else:
        sentences.append("No meetings match an account.")
    if gaps == 1:
        sentences.append("One meeting has no matching account.")
    elif gaps:
        sentences.append(f"{spell(gaps).capitalize()} meetings have no matching account.")
    stale = len(section.stale)
    if stale == 1:
        sentences.append(f"One open opportunity has not been updated in {stale_days} days.")
    elif stale:
        sentences.append(
            f"{spell(stale).capitalize()} open opportunities have not been updated "
            f"in {stale_days} days."
        )
    else:
        sentences.append(f"No open opportunity has been quiet for {stale_days} days.")
    pipeline = len(section.pipeline)
    if pipeline == 1:
        sentences.append("One open deal closes this month.")
    elif pipeline:
        sentences.append(f"{spell(pipeline).capitalize()} open deals close this month.")
    else:
        sentences.append("Nothing open closes this month.")
    if section.warnings:
        sentences.append("Part of the CRM could not be read.")
    return " ".join(sentences)
