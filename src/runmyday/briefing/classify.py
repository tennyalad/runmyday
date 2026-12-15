from dataclasses import dataclass

from runmyday.domain import Event
from runmyday.formatting import format_time, join_and


@dataclass(frozen=True)
class ClassifiedEvent:
    event: Event
    flags: tuple[str, ...]
    notes: tuple[str, ...]
    also_recorded_as: tuple[str, ...]
    clashes_with: tuple[str, ...]
    duplicate_events: tuple[Event, ...]


def normalise_title(title: str) -> str:
    return " ".join(title.casefold().split())


def classify(events: list[Event], *, user_name: str) -> list[ClassifiedEvent]:
    """Collapse duplicate copies, then flag real overlaps.

    A duplicate is the same event recorded twice: the same title and the same
    start. A clash is two different events whose times overlap. Copies of one
    event are not treated as a clash with each other. All-day entries are kept
    but do not clash with timed meetings.
    """

    groups: dict[tuple[str, object], list[Event]] = {}
    order: list[tuple[str, object]] = []
    for event in sorted(events, key=lambda item: (item.start, item.id)):
        key = (normalise_title(event.title), event.start)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(event)

    primaries: list[tuple[Event, list[Event]]] = []
    for key in order:
        group = groups[key]
        primary = _primary(group, user_name)
        others = [event for event in group if event.id != primary.id]
        primaries.append((primary, others))

    clashes: dict[str, list[Event]] = {primary.id: [] for primary, _ in primaries}
    for index, (left, _) in enumerate(primaries):
        for right, _ in primaries[index + 1 :]:
            if _overlaps(left, right):
                clashes[left.id].append(right)
                clashes[right.id].append(left)

    classified: list[ClassifiedEvent] = []
    for primary, others in primaries:
        flags: list[str] = []
        notes: list[str] = []
        if others:
            flags.append("duplicate")
            names = join_and(sorted({event.calendar_name for event in others}))
            notes.append(
                f"Also on the {names} calendar at the same time. It is one meeting, recorded twice."
            )
        overlapping = clashes[primary.id]
        if overlapping:
            flags.append("clash")
            for other in overlapping:
                notes.append(
                    f"Overlaps {other.title} ({format_time(other.start)}–{format_time(other.end)})."
                )
        classified.append(
            ClassifiedEvent(
                event=primary,
                flags=tuple(flags),
                notes=tuple(notes),
                also_recorded_as=tuple(sorted(event.id for event in others)),
                clashes_with=tuple(other.id for other in overlapping),
                duplicate_events=tuple(others),
            )
        )
    return classified


def group_is_notable(item: ClassifiedEvent) -> bool:
    if item.event.notable:
        return True
    return any(event.notable for event in item.duplicate_events)


def _primary(group: list[Event], user_name: str) -> Event:
    for event in group:
        if event.calendar_name == user_name:
            return event
    return min(group, key=lambda event: event.id)


def _overlaps(left: Event, right: Event) -> bool:
    if left.all_day or right.all_day:
        return False
    return left.start < right.end and right.start < left.end
