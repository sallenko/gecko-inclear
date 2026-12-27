"""Levels that can be set in in.clear."""

from homeassistant.components.number import NumberEntity, NumberEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import InClearConfigEntry
from .decode import POS_BOOST_LEVEL, POS_MAINTENANCE_LEVEL
from .entity import InClearEntity

MAINTENANCE = NumberEntityDescription(
    key="set_maintenance_level",
    translation_key="set_maintenance_level",
    native_min_value=1,
    native_max_value=20,
    native_step=1,
)
BOOST = NumberEntityDescription(
    key="set_boost_level",
    translation_key="set_boost_level",
    native_min_value=1,
    native_max_value=8,
    native_step=1,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InClearConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the numbers."""
    async_add_entities(
        [
            MaintenanceLevel(entry.runtime_data, MAINTENANCE),
            BoostLevel(entry.runtime_data, BOOST),
        ]
    )


class MaintenanceLevel(InClearEntity, NumberEntity):
    """How much bromine in.clear makes every day."""

    @property
    def native_value(self) -> float:
        """Return the level the spa reports."""
        return self.coordinator.data.spa.maintenance_level

    async def async_set_native_value(self, value: float) -> None:
        """Set the level."""
        level = int(value)
        await self.coordinator.async_write(
            POS_MAINTENANCE_LEVEL, level, lambda spa: spa.maintenance_level == level
        )


class BoostLevel(InClearEntity, NumberEntity):
    """How long a boost runs."""

    @property
    def native_value(self) -> float:
        """Return the level the spa reports."""
        return self.coordinator.data.spa.boost_level

    async def async_set_native_value(self, value: float) -> None:
        """Set the level."""
        level = int(value)
        await self.coordinator.async_write(
            POS_BOOST_LEVEL, level, lambda spa: spa.boost_level == level
        )
