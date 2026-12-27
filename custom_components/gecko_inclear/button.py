"""Starts the salt measurement."""

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import InClearConfigEntry
from .decode import ACTION_MEASURE_ON, POS_ACTION
from .entity import InClearEntity

MEASURE = ButtonEntityDescription(key="measure_salt", translation_key="measure_salt")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InClearConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the button."""
    async_add_entities([MeasureSaltButton(entry.runtime_data, MEASURE)])


class MeasureSaltButton(InClearEntity, ButtonEntity):
    """Starts the same test as the keypad. The spa ends it after 15 minutes."""

    async def async_press(self) -> None:
        """Start the measurement."""
        await self.coordinator.async_write(
            POS_ACTION, ACTION_MEASURE_ON, lambda spa: spa.measuring
        )
