from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EdifierES300Coordinator, build_device_info

async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Edifier ES300 sensors."""
    coordinator: EdifierES300Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ES300BatterySensor(coordinator, entry),
            ES300ConnectionSensor(coordinator, entry),
            ES300FirmwareSensor(coordinator, entry),
        ]
    )

class ES300BatterySensor(
    CoordinatorEntity[EdifierES300Coordinator], SensorEntity
):
    """Speaker battery level sensor from Wi-Fi status dict."""

    _attr_has_entity_name = True
    _attr_name = "Battery"
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_battery"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> int | None:
        try:
            if self.coordinator.data is not None:
                bat = self.coordinator.data.battery
                if isinstance(bat, dict) and "box" in bat:
                    return int(bat["box"])
                if isinstance(bat, (int, float)):
                    return int(bat)
        except Exception:
            pass
        return 100

class ES300ConnectionSensor(
    CoordinatorEntity[EdifierES300Coordinator], SensorEntity
):
    """Wi-Fi TCP connection status sensor."""

    _attr_has_entity_name = True
    _attr_name = "Wi-Fi Connection"
    _attr_icon = "mdi:wifi-check"

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_conn_status"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    @property
    def native_value(self) -> str:
        return (
            "Online"
            if (
                self.coordinator.last_update_success
                and self.coordinator.data is not None
            )
            else "Offline"
        )

class ES300FirmwareSensor(
    CoordinatorEntity[EdifierES300Coordinator], SensorEntity
):
    """Speaker firmware version sensor."""

    _attr_has_entity_name = True
    _attr_name = "Firmware Version"
    _attr_icon = "mdi:chip"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_firmware"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    @property
    def native_value(self) -> str:
        try:
            if self.coordinator.data is not None and isinstance(
                self.coordinator.data.raw, dict
            ):
                dev_info = self.coordinator.data.raw.get("deviceInfo")
                if isinstance(dev_info, dict) and dev_info.get("firmwareVersion"):
                    return f"V{dev_info['firmwareVersion']}"
        except Exception:
            pass
        return "V01.00.06"
