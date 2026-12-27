"""Start and stop of the filtration passes."""

from __future__ import annotations

from dataclasses import replace
from datetime import time
from typing import Any

from homeassistant.components.time import TimeEntity, TimeEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, PASS_COUNT
from .coordinator import InClearConfigEntry, InClearCoordinator
from .entity import InClearEntity

LAST_MINUTE = 23 * 60 + 59


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InClearConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the times."""
    async_add_entities(
        kind(entry.runtime_data, slot)
        for slot in range(PASS_COUNT)
        for kind in (PassStart, PassStop)
    )


class PassTime(InClearEntity, TimeEntity):
    """One end of a filtration pass."""

    _end: str

    def __init__(self, coordinator: InClearCoordinator, slot: int) -> None:
        """Initialize."""
        key = f"pass_{slot + 1}_{self._end}"
        super().__init__(
            coordinator, TimeEntityDescription(key=key, translation_key=key)
        )
        self._slot = slot

    @property
    def _pass(self) -> Any:
        passes = self.coordinator.data.passes or ()
        return passes[self._slot] if self._slot < len(passes) else None

    @property
    def available(self) -> bool:
        """Return true while the pass exists."""
        return super().available and self._pass is not None

    @property
    def native_value(self) -> time | None:
        """Return the time the spa reports."""
        if (item := self._pass) is None:
            return None
        return time(
            getattr(item, f"{self._end}_hour"), getattr(item, f"{self._end}_minute")
        )


class PassStart(PassTime):
    """When a pass starts. The length of the pass is kept."""

    _end = "start"

    async def async_set_value(self, value: time) -> None:
        """Move the pass."""

        def change(old: Any) -> Any:
            if old is None:
                raise _bad_time()
            start = value.hour * 60 + value.minute
            length = (old.stop_hour - old.start_hour) * 60 + (
                old.stop_minute - old.start_minute
            )
            stop = min(start + length, LAST_MINUTE) if length > 0 else start
            if stop <= start:
                raise _bad_time()
            return replace(
                old,
                start_hour=value.hour,
                start_minute=value.minute,
                stop_hour=stop // 60,
                stop_minute=stop % 60,
            )

        await self.coordinator.async_change_filtration(self._slot, change)


class PassStop(PassTime):
    """When a pass stops."""

    _end = "stop"

    async def async_set_value(self, value: time) -> None:
        """Change the length of the pass."""

        def change(old: Any) -> Any:
            if old is None or (value.hour, value.minute) <= (
                old.start_hour,
                old.start_minute,
            ):
                raise _bad_time()
            return replace(old, stop_hour=value.hour, stop_minute=value.minute)

        await self.coordinator.async_change_filtration(self._slot, change)


def _bad_time() -> ServiceValidationError:
    return ServiceValidationError(translation_domain=DOMAIN, translation_key="bad_time")
