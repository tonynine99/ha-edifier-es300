from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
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

EQ_BAND_NAMES = [
    "EQ 62 Hz",
    "EQ 250 Hz",
    "EQ 1 kHz",
    "EQ 4 kHz",
    "EQ 8 kHz",
    "EQ 16 kHz",
]

async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Edifier ES300 number entities."""
    coordinator: EdifierES300Coordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[NumberEntity] = [
        ES300VolumeNumber(coordinator, entry),
        ES300BrightnessNumber(coordinator, entry),
    ]
    for idx in range(6):
        entities.append(ES300EqBandNumber(coordinator, entry, idx))
    async_add_entities(entities)

class ES300VolumeNumber(CoordinatorEntity[EdifierES300Coordinator], NumberEntity):
    """Volume slider (0-30)."""

    _attr_has_entity_name = True
    _attr_name = "Volume"
    _attr_icon = "mdi:volume-high"
    _attr_native_min_value = 0
    _attr_native_max_value = 30
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_volume"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    @property
    def native_value(self) -> float | None:
        return (
            float(self.coordinator.data.volume)
            if self.coordinator.data is not None
            else None
        )

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_cmd("volume", int(value))

class ES300BrightnessNumber(
    CoordinatorEntity[EdifierES300Coordinator], NumberEntity
):
    """Ambient light brightness slider (0-100)."""

    _attr_has_entity_name = True
    _attr_name = "Light Brightness"
    _attr_icon = "mdi:brightness-6"
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 5
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_brightness"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._val = 60.0

    @property
    def native_value(self) -> float:
        if self.coordinator.data is not None:
            info = parse_light_info(self.coordinator.data.light_effect)
            if isinstance(info["brightness"], int):
                self._val = float(info["brightness"])
        return self._val

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_cmd("brightness", int(value))
        self._val = float(value)
        self.async_write_ha_state()

class ES300EqBandNumber(CoordinatorEntity[EdifierES300Coordinator], NumberEntity):
    """6-band custom EQ slider (-3.0 to +3.0 dB)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:tune-vertical"
    _attr_native_min_value = -3.0
    _attr_native_max_value = 3.0
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = "dB"
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry, band: int
    ) -> None:
        super().__init__(coordinator)
        self._band = band
        self._attr_name = EQ_BAND_NAMES[band]
        self._attr_unique_id = f"{entry.entry_id}_eq_band_{band + 1}"
        self._attr_device_info = build_device_info(entry, coordinator.data)

    @property
    def native_value(self) -> float | None:
        if (
            self.coordinator.data is not None
            and self.coordinator.data.eq_gains
            and len(self.coordinator.data.eq_gains) > self._band
        ):
            return self.coordinator.data.eq_gains[self._band] / 10.0
        return 0.0

    async def async_set_native_value(self, value: float) -> None:
        gains = (
            list(self.coordinator.data.eq_gains)
            if (self.coordinator.data is not None and self.coordinator.data.eq_gains)
            else [0, 0, 0, 0, 0, 0]
        )
        while len(gains) < 6:
            gains.append(0)
        gains[self._band] = int(round(value * 10))
        await self.coordinator.async_cmd("eq_custom", tuple(gains[:6]))
