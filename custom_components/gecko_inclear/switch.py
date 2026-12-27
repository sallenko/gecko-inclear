"""The in.clear boost."""

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import InClearConfigEntry
from .decode import ACTION_BOOST_OFF, ACTION_BOOST_ON, POS_ACTION, SALT_HIGH, SALT_LOW
from .entity import InClearEntity

BOOST = SwitchEntityDescription(key="boost", translation_key="boost")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InClearConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switch."""
    async_add_entities([BoostSwitch(entry.runtime_data, BOOST)])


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
