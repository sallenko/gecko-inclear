"""The in.clear boost."""

from datetime import time
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, PASS_COUNT
from .coordinator import InClearConfigEntry, InClearCoordinator
from .decode import ACTION_BOOST_OFF, ACTION_BOOST_ON, POS_ACTION, SALT_HIGH, SALT_LOW
from .entity import InClearEntity
from .schedule import EVERY_DAY

# What a pass is set to when it is turned on, every day
DEFAULTS = ((time(8), time(12)), (time(16), time(20)))

BOOST = SwitchEntityDescription(key="boost", translation_key="boost")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InClearConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switch."""
    async_add_entities(
        [
            BoostSwitch(entry.runtime_data, BOOST),
            *(PassSwitch(entry.runtime_data, slot) for slot in range(PASS_COUNT)),
        ]
    )


class BoostSwitch(InClearEntity, SwitchEntity):
    """Makes extra bromine for the time that the boost level gives."""

    @property
    def is_on(self) -> bool:
        """Return true while there is boost left to run."""
        return self.coordinator.data.spa.boost_remaining > 0

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start a boost, unless it would only wear the cell."""
        spa = self.coordinator.data.spa
        if not spa.inclear_on or spa.salt in (SALT_LOW, SALT_HIGH):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="boost_blocked"
            )
        await self.coordinator.async_write(
            POS_ACTION, ACTION_BOOST_ON, lambda spa: spa.boost_remaining > 0
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the boost."""
        await self.coordinator.async_write(
            POS_ACTION, ACTION_BOOST_OFF, lambda spa: spa.boost_remaining == 0
        )


class PassSwitch(InClearEntity, SwitchEntity):
    """A filtration pass. Turning it off removes it from the spa."""

    def __init__(self, coordinator: InClearCoordinator, slot: int) -> None:
        """Initialize."""
        key = f"pass_{slot + 1}"
        super().__init__(
            coordinator, SwitchEntityDescription(key=key, translation_key=key)
        )
        self._slot = slot

    @property
    def available(self) -> bool:
        """Return true if this pass exists, or is the next one to add."""
        passes = self.coordinator.data.passes
        return super().available and passes is not None and self._slot <= len(passes)

    @property
    def is_on(self) -> bool:
        """Return true if the spa has this pass."""
        return self._slot < len(self.coordinator.data.passes or ())

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Add the pass."""
        from geckolib import (  # noqa: PLC0415
            GeckoWatercareSchedule,
            GeckoWatercareScheduleType,
        )

        start, stop = DEFAULTS[self._slot]

        def change(old: Any) -> Any:
            return old or GeckoWatercareSchedule(
                0,
                GeckoWatercareScheduleType.FILTRATION,
                0,
                *EVERY_DAY,
                start.hour,
                start.minute,
                stop.hour,
                stop.minute,
            )

        await self.coordinator.async_change_filtration(self._slot, change)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Remove the pass."""
        await self.coordinator.async_change_filtration(self._slot, lambda old: None)
