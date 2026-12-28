from __future__ import annotations

from edifier_es300 import EqPreset, LightColor, LightEffect, Source
from homeassistant.components.select import SelectEntity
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

EQ_MAP = {
    "Classic": EqPreset.CLASSIC,
    "Monitor": EqPreset.MONITOR,
    "Game": EqPreset.GAME,
    "Vocal": EqPreset.VOCAL,
    "Customized": EqPreset.CUSTOMIZED,
}
REV_EQ_MAP = {0: "Classic", 1: "Monitor", 2: "Game", 3: "Vocal", 4: "Customized"}

EFFECT_MAP = {
    "Static": LightEffect.STATIC,
    "Breathing": LightEffect.BREATHING,
    "Waterflow": LightEffect.WATERFLOW,
}
REV_EFFECT_MAP = {1: "Static", 2: "Breathing", 3: "Waterflow"}

COLOR_MAP = {
    "Yellow": LightColor.YELLOW,
    "White": LightColor.WHITE,
}

SRC_MAP = {
    "🔴 USB": Source.USB,
    "🟢 AUX": Source.AUX,
    "🔵 Bluetooth": Source.BLUETOOTH,
    "⚪ Wi-Fi / AirPlay": Source.AIRPLAY,
}
REV_SRC_MAP = {
    0: "🔵 Bluetooth",
    1: "🟢 AUX",
    2: "🔴 USB",
    3: "⚪ Wi-Fi / AirPlay",
}

TIMER_OPTIONS = [
    "Off",
    "15 min",
    "30 min",
    "60 min",
    "180 min",
    "720 min",
    "1440 min",
]

async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Edifier ES300 select entities."""
    coordinator: EdifierES300Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ES300EqSelect(coordinator, entry),
            ES300LightEffectSelect(coordinator, entry),
            ES300LightColorSelect(coordinator, entry),
            ES300SourceSelect(coordinator, entry),
            ES300SleepTimerSelect(coordinator, entry),
        ]
    )

class ES300EqSelect(CoordinatorEntity[EdifierES300Coordinator], SelectEntity):
    """Equalizer preset selector."""

    _attr_has_entity_name = True
    _attr_name = "Equalizer"
    _attr_icon = "mdi:equalizer"
    _attr_options = list(EQ_MAP.keys())

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_eq_select"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._cur = "Classic"

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        try:
            if self.coordinator.data is not None:
                idx = int(self.coordinator.data.eq_selected_index)
                if idx in REV_EQ_MAP:
                    self._cur = REV_EQ_MAP[idx]
        except Exception:
            pass
        return self._cur

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_cmd("eq_preset", EQ_MAP[option])
        self._cur = option
        self.async_write_ha_state()

class ES300LightEffectSelect(
    CoordinatorEntity[EdifierES300Coordinator], SelectEntity
):
    """Ambient light effect selector."""

    _attr_has_entity_name = True
    _attr_name = "Light Effect"
    _attr_icon = "mdi:shimmer"
    _attr_options = list(EFFECT_MAP.keys())

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_light_effect"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._cur = "Static"

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        try:
            if self.coordinator.data is not None:
                info = parse_light_info(self.coordinator.data.light_effect)
                idx = info["effect_idx"]
                if idx in REV_EFFECT_MAP:
                    self._cur = REV_EFFECT_MAP[idx]
        except Exception:
            pass
        return self._cur

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_cmd("light_effect", EFFECT_MAP[option])
        self._cur = option
        self.async_write_ha_state()

class ES300LightColorSelect(
    CoordinatorEntity[EdifierES300Coordinator], SelectEntity
):
    """Ambient light color selector."""

    _attr_has_entity_name = True
    _attr_name = "Light Color"
    _attr_icon = "mdi:palette"
    _attr_options = list(COLOR_MAP.keys())

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_light_color"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._cur = "Yellow"

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        try:
            if self.coordinator.data is not None and isinstance(
                self.coordinator.data.light_effect, dict
            ):
                color = self.coordinator.data.light_effect.get("color")
                if isinstance(color, dict):
                    g = color.get("g", 170)
                    self._cur = "White" if g >= 240 else "Yellow"
        except Exception:
            pass
        return self._cur

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_cmd("light_color", COLOR_MAP[option])
        self._cur = option
        self.async_write_ha_state()

class ES300SourceSelect(CoordinatorEntity[EdifierES300Coordinator], SelectEntity):
    """Input source selector with real LED color indicators."""

    _attr_has_entity_name = True
    _attr_name = "Input Source"
    _attr_icon = "mdi:led-on"
    _attr_options = list(SRC_MAP.keys())

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_source"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._cur = "🔴 USB"

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        try:
            if self.coordinator.data is not None:
                raw = self.coordinator.data.input_source
                if isinstance(raw, dict):
                    idx = raw.get("selectedIndex")
                    if idx in REV_SRC_MAP:
                        self._cur = REV_SRC_MAP[idx]
                elif isinstance(raw, int) and raw in REV_SRC_MAP:
                    self._cur = REV_SRC_MAP[raw]
        except Exception:
            pass
        return self._cur

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_cmd("input_source", SRC_MAP[option])
        self._cur = option
        self.async_write_ha_state()

class ES300SleepTimerSelect(
    CoordinatorEntity[EdifierES300Coordinator], SelectEntity
):
    """Sleep timer selector."""

    _attr_has_entity_name = True
    _attr_name = "Sleep Timer"
    _attr_icon = "mdi:timer-outline"
    _attr_options = TIMER_OPTIONS

    def __init__(
        self, coordinator: EdifierES300Coordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_sleep_timer"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._cur = "Off"

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self) -> str:
        return self._cur

    async def async_select_option(self, option: str) -> None:
        minutes = 0 if option == "Off" else int(option.split()[0])
        await self.coordinator.async_cmd("timer_shutdown", minutes)
        self._cur = option
        self.async_write_ha_state()
