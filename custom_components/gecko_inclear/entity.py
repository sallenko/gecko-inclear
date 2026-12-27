"""Base entity for Gecko in.clear."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import InClearCoordinator


class InClearEntity(CoordinatorEntity[InClearCoordinator]):
    """An entity fed by the coordinator."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: InClearCoordinator, description: EntityDescription
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self.entity_description = description
        spa_id = coordinator.data.spa_id
        self._attr_unique_id = f"{spa_id}-{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, spa_id)},
            name="Spabad in.clear",
            manufacturer="Gecko Alliance",
            model="in.clear",
            entry_type=DeviceEntryType.SERVICE,
        )
