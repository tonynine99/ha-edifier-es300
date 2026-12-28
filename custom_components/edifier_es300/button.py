from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EdifierES300Coordinator, build_device_info

async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Edifier ES300 button entities."""
    coordinator: EdifierES300Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ES300RefreshButton(coordinator, entry)])

class ES300RefreshButton(CoordinatorEntity[EdifierES300Coordinator], ButtonEntity):
    """Manual status refresh button."""

    _attr_has_entity_name = True
    _attr_name = "Refresh Status"
    _attr_icon = "mdi:refresh"

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_refresh"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    async def async_press(self) -> None:
        await self.coordinator.async_request_refresh()
