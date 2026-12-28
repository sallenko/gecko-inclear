"""Sensors for Gecko in.clear."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import InClearConfigEntry, InClearData
from .decode import SALT_STATES
from .entity import InClearEntity
from .schedule import hours_per_day


@dataclass(frozen=True, kw_only=True)
class InClearSensorDescription(SensorEntityDescription):
    """Describes a sensor."""

    value: Callable[[InClearData], str | float | None]


def _times(times: list[str] | None) -> str | None:
    if times is None:
        return None
    return ", ".join(times)[:255] or "–"


SENSORS = (
    InClearSensorDescription(
        key="salt",
        translation_key="salt",
        device_class=SensorDeviceClass.ENUM,
        options=SALT_STATES,
        value=lambda data: data.spa.salt,
    ),
    InClearSensorDescription(
        key="maintenance_level",
        translation_key="maintenance_level",
        value=lambda data: data.spa.maintenance_level,
    ),
    InClearSensorDescription(
        key="boost_level",
        translation_key="boost_level",
        value=lambda data: data.spa.boost_level,
    ),
    InClearSensorDescription(
        key="boost_hours",
        translation_key="boost_hours",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        value=lambda data: data.spa.boost_hours,
    ),
    InClearSensorDescription(
        key="cell_current",
        translation_key="cell_current",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda data: data.spa.cell_current,
    ),
    InClearSensorDescription(
        key="boost_remaining",
        translation_key="boost_remaining",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda data: data.spa.boost_remaining,
    ),
    InClearSensorDescription(
        key="salt_level",
        translation_key="salt_level",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.salt.level if data.salt else None,
    ),
    InClearSensorDescription(
        key="salt_measured",
        translation_key="salt_measured",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda data: data.salt.measured if data.salt else None,
    ),
    InClearSensorDescription(
        key="salt_raw",
        translation_key="salt_raw",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda data: data.spa.salt_raw,
    ),
    InClearSensorDescription(
        key="heater_temp",
        translation_key="heater_temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda data: data.spa.heater_temp,
    ),
    InClearSensorDescription(
        key="filtration",
        translation_key="filtration",
        value=lambda data: _times(data.filtration),
    ),
    InClearSensorDescription(
        key="filtration_hours",
        translation_key="filtration_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        value=lambda data: (
            None if data.passes is None else hours_per_day(data.passes)
        ),
    ),
    InClearSensorDescription(
        key="economy",
        translation_key="economy",
        value=lambda data: _times(data.economy),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InClearConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(InClearSensor(entry.runtime_data, item) for item in SENSORS)


class InClearSensor(InClearEntity, SensorEntity):
    """A value read from the spa."""

    entity_description: InClearSensorDescription

    @property
    def native_value(self) -> str | float | None:
        """Return the value."""
        return self.entity_description.value(self.coordinator.data)
