from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import (
    EdifierES300Coordinator,
    build_device_info,
    parse_light_info,
)

async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Edifier ES300 switches."""
    coordinator: EdifierES300Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ES300LightSwitch(coordinator, entry),
            ES300MuteSwitch(coordinator, entry),
            ES300NightModeSwitch(coordinator, entry),
        ]
    )

class ES300LightSwitch(CoordinatorEntity[EdifierES300Coordinator], SwitchEntity):
    """Switch for Edifier ES300 ambient light."""

    _attr_has_entity_name = True
    _attr_name = "Light"
    _attr_icon = "mdi:led-strip-variant"

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_light"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._is_on = True

    @property
    def is_on(self) -> bool:
        if self.coordinator.night_mode:
            return False
        if self.coordinator.data is not None:
            info = parse_light_info(self.coordinator.data.light_effect)
            self._is_on = info["is_on"]
        return self._is_on

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_cmd("light_switch", True)
        self._is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_cmd("light_switch", False)
        self._is_on = False
        self.async_write_ha_state()

class ES300MuteSwitch(CoordinatorEntity[EdifierES300Coordinator], SwitchEntity):
    """Software mute switch."""

    _attr_has_entity_name = True
    _attr_name = "Mute"
    _attr_icon = "mdi:volume-off"

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_mute"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    @property
    def is_on(self) -> bool:
        return bool(
            self.coordinator.data is not None and self.coordinator.data.volume == 0
        )

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_mute(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_mute(False)

class ES300NightModeSwitch(
    CoordinatorEntity[EdifierES300Coordinator], SwitchEntity
):
    """Night Mode switch (dims lights and silences volume safely)."""

    _attr_has_entity_name = True
    _attr_name = "Night Mode"
    _attr_icon = "mdi:weather-night"

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_night_mode"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    @property
    def is_on(self) -> bool:
        return self.coordinator.night_mode

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_night_mode(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_night_mode(False)
