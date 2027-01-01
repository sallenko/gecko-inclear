"""The filtration passes of the active Water Care mode."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

FILTRATION = 2
DAY_MINUTES = 24 * 60

# Start day, stop day, start hour, start minute, stop hour, stop minute
type Times = tuple[int, int, int, int, int, int]

# Every day 08-12 and 16-20, until other times have been seen
MAIN_DEFAULTS: tuple[Times, ...] = ((0, 6, 8, 0, 12, 0), (0, 6, 16, 0, 20, 0))
# The last pass is an extra one, 00:00-00:30
DEFAULTS: tuple[Times, ...] = (*MAIN_DEFAULTS, (0, 6, 0, 0, 0, 30))
EXTRA = len(MAIN_DEFAULTS)


def get_passes(water_care: Any) -> tuple[Any, ...] | None:
    """Get the filtration passes in the order the spa has them."""
    if not water_care.schedules or water_care.mode is None:
        # Not every in.touch2 answers the schedule request
        return None
    return tuple(
        item
        for item in water_care.schedules_for_mode(water_care.mode)
        if int(item.schedule_type) == FILTRATION
    )


def times(item: Any) -> Times:
    """Get what a pass does, without its number."""
    return (
        int(item.start_day),
        int(item.stop_day),
        item.start_hour,
        item.start_minute,
        item.stop_hour,
        item.stop_minute,
    )


def hours_per_day(items: tuple[Any, ...]) -> float:
    """Get the average filtration time, counting overlapping passes once."""
    minutes = set().union(*(_week(times(item)) for item in items))
    return round(len(minutes) / 60 / 7, 1)


def overlap(one: Times, other: Times) -> bool:
    """Tell if two passes run at the same time some day."""
    return not _week(one).isdisjoint(_week(other))


def _week(item: Times) -> set[int]:
    """Get every minute of the week that a pass runs. It may pass midnight."""
    first, last, start_hour, start_minute, stop_hour, stop_minute = item
    start = start_hour * 60 + start_minute
    length = (stop_hour * 60 + stop_minute - start) % DAY_MINUTES
    return {
        (day * DAY_MINUTES + minute) % (7 * DAY_MINUTES)
        for day in range(first, first + (last - first) % 7 + 1)
        for minute in range(start, start + length)
    }


@dataclass
class Place:
    """What is remembered of one numbered pass."""

    times: Times
    used: bool = False


def default_places() -> list[Place]:
    """Get the places before anything has been seen."""
    return [Place(item) for item in DEFAULTS]


def fill_places(places: list[Place]) -> list[Place]:
    """Add the places that an older version did not save."""
    return places + default_places()[len(places) :]


def assign(items: tuple[Any, ...], places: list[Place]) -> list[Any]:
    """Put the passes of the spa in their places, and remember them.

    The spa only numbers its passes by position, so taking away the first one
    renames the second. A pass is recognized by its times instead.

    The extra place only takes a pass with exactly its own times, so that what
    turns the extra pass off can never remove a pass made on the keypad.
    """
    found: list[Any] = [None] * len(places)
    left = list(items)

    def take(index: int, item: Any) -> None:
        found[index] = item
        left.remove(item)

    by_use = sorted(range(len(places)), key=lambda index: not places[index].used)
    for index in by_use:
        for item in left:
            if times(item) == places[index].times:
                take(index, item)
                break
    for index in by_use:
        if index != EXTRA and found[index] is None and left:
            take(index, left[0])
    for place, item in zip(places, found, strict=True):
        place.used = item is not None
        if item is not None:
            place.times = times(item)
    return found


def next_times(index: int, places: list[Place], items: tuple[Any, ...]) -> Times | None:
    """Get the times that a pass would be given when it is turned on."""
    others = () if index == EXTRA else MAIN_DEFAULTS
    for wanted in (places[index].times, DEFAULTS[index], *others):
        if not any(overlap(wanted, times(item)) for item in items):
            return wanted
    return None
