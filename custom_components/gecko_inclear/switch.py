"""The in.clear boost."""

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, PASS_COUNT
from .coordinator import InClearConfigEntry, InClearCoordinator
from .decode import ACTION_BOOST_OFF, ACTION_BOOST_ON, POS_ACTION, SALT_HIGH, SALT_LOW
from .entity import InClearEntity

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
        """Return true if the spa tells its passes."""
        return super().available and bool(self.coordinator.data.places)

    @property
    def is_on(self) -> bool:
        """Return true if the spa has this pass."""
        places = self.coordinator.data.places
        return bool(places) and places[self._slot].item is not None

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """Return the times that turning on would give."""
        places = self.coordinator.data.places
        if not places or (wanted := places[self._slot].next_times) is None:
            return None
        return {
            "next_start": f"{wanted[2]:02d}:{wanted[3]:02d}",
            "next_stop": f"{wanted[4]:02d}:{wanted[5]:02d}",
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Add the pass."""
        from geckolib import (  # noqa: PLC0415
            GeckoWatercareSchedule,
            GeckoWatercareScheduleType,
        )

        places = self.coordinator.data.places
        wanted = places[self._slot].next_times if places else None
        if self.is_on:
            return
        if wanted is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="overlap"
            )

        def change(old: Any) -> Any:
            return old or GeckoWatercareSchedule(
                0,
                GeckoWatercareScheduleType.FILTRATION,
                0,
                *wanted,
            )

        await self.coordinator.async_change_filtration(self._slot, change)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Remove the pass."""
        await self.coordinator.async_change_filtration(self._slot, lambda old: None)
