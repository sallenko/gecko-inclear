"""Binary sensors for Gecko in.clear."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import InClearConfigEntry, InClearData
from .entity import InClearEntity


@dataclass(frozen=True, kw_only=True)
class InClearBinaryDescription(BinarySensorEntityDescription):
    """Describes a binary sensor."""

    value: Callable[[InClearData], bool | None]


BINARY_SENSORS = (
    InClearBinaryDescription(
        key="inclear_on",
        translation_key="inclear_on",
        value=lambda data: data.spa.inclear_on,
    ),
    InClearBinaryDescription(
        key="generating",
        translation_key="generating",
        device_class=BinarySensorDeviceClass.RUNNING,
        value=lambda data: data.spa.cell_current > 0,
    ),
    InClearBinaryDescription(
        key="inclear_flow",
        translation_key="inclear_flow",
        value=lambda data: data.spa.inclear_flow,
    ),
    InClearBinaryDescription(
        key="measuring",
        translation_key="measuring",
        device_class=BinarySensorDeviceClass.RUNNING,
        value=lambda data: data.spa.measuring,
    ),
    InClearBinaryDescription(
        key="inclear_flow_error",
        translation_key="inclear_flow_error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value=lambda data: data.spa.inclear_flow_error,
    ),
    InClearBinaryDescription(
        key="supply_error",
        translation_key="supply_error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value=lambda data: data.spa.supply_error,
    ),
    InClearBinaryDescription(
        key="compatibility_error",
        translation_key="compatibility_error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value=lambda data: data.spa.compatibility_error,
    ),
    InClearBinaryDescription(
        key="heater_flow",
        translation_key="heater_flow",
        value=lambda data: data.spa.heater_flow,
    ),
    InClearBinaryDescription(
        key="stale",
        translation_key="stale",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value=lambda data: data.stale,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InClearConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    async_add_entities(
        InClearBinarySensor(entry.runtime_data, item) for item in BINARY_SENSORS
    )


class InClearBinarySensor(InClearEntity, BinarySensorEntity):
    """An on/off value read from the spa."""

    entity_description: InClearBinaryDescription

    @property
    def is_on(self) -> bool | None:
        """Return the value."""
        return self.entity_description.value(self.coordinator.data)
