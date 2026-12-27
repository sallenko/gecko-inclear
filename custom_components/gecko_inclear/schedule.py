"""The filtration passes of the active Water Care mode."""

from __future__ import annotations

from typing import Any

FILTRATION = 2
EVERY_DAY = (0, 6)
DAY_MINUTES = 24 * 60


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


def times(item: Any) -> tuple[int, ...]:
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
    minutes: set[tuple[int, int]] = set()
    for item in items:
        first, last, *_ = times(item)
        start = item.start_hour * 60 + item.start_minute
        length = (item.stop_hour * 60 + item.stop_minute - start) % DAY_MINUTES
        for day in range(first, first + (last - first) % 7 + 1):
            for minute in range(start, start + length):
                minutes.add(((day + minute // DAY_MINUTES) % 7, minute % DAY_MINUTES))
    return round(len(minutes) / 60 / 7, 1)
