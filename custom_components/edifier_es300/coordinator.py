from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

from edifier_es300 import ES300, EqPreset, LightEffect, Status
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_HOST, DOMAIN, SCAN_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1


def build_device_info(
    entry: ConfigEntry, status: Status | None = None
) -> DeviceInfo:
    """Build custom DeviceInfo passport for Edifier ES300."""
    fw = getattr(status, "firmware", None) or "V01.00.06"
    host = entry.data.get(CONF_HOST, "")
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Edifier ES300",
        manufacturer="TN9",
        model="ES300",
        sw_version=str(fw),
        hw_version="Wi-Fi TCP :8080 + USB Audio",
        configuration_url=f"http://{host}" if host else None,
    )


def parse_light_info(raw: Any) -> dict[str, Any]:
    """Extract light switch, effect index and brightness from ES300 v01.00.06 status."""
    if isinstance(raw, dict):
        return {
            "is_on": bool(raw.get("lightSwitch", 1)),
            "effect_idx": raw.get("selectedIndex"),
            "brightness": raw.get("brightness"),
        }
    if isinstance(raw, int):
        return {"is_on": True, "effect_idx": raw, "brightness": None}
    return {"is_on": True, "effect_idx": None, "brightness": None}


class EdifierES300Coordinator(DataUpdateCoordinator[Status | None]):
    """Coordinator for Edifier ES300 local Wi-Fi control."""

    def __init__(
        self, hass: HomeAssistant, host: str, port: int, entry_id: str
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{host}",
            update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS),
        )
        self.host = host
        self.port = port
        self._lock = asyncio.Lock()
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}_night_{entry_id}"
        )
        self.night_mode: bool = False
        self._saved_night: dict[str, Any] = {}
        self._saved_mute_vol: int | None = None

    async def async_load_night_state(self) -> None:
        """Restore persisted Night Mode snapshot after HA restart."""
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self.night_mode = bool(stored.get("night_mode", False))
            snapshot = stored.get("snapshot")
            self._saved_night = snapshot if isinstance(snapshot, dict) else {}

    async def _async_save_night_state(self) -> None:
        """Persist Night Mode snapshot to HA storage."""
        await self._store.async_save(
            {
                "night_mode": self.night_mode,
                "snapshot": self._saved_night,
            }
        )

    async def _async_update_data(self) -> Status | None:
        async with self._lock:
            try:
                async def _poll() -> Status:
                    async with ES300(self.host, self.port) as dev:
                        return await dev.status()

                return await asyncio.wait_for(_poll(), timeout=8.0)
            except Exception as err:
                raise UpdateFailed(
                    f"Cannot reach Edifier ES300 at {self.host}:{self.port}: {err}"
                ) from err

    async def async_cmd(self, method_name: str, *args: Any) -> Status | None:
        """Execute a speaker command safely and refresh actual status."""
        async with self._lock:
            try:
                async def _run() -> Status:
                    async with ES300(self.host, self.port) as dev:
                        await getattr(dev, method_name)(*args)
                        await asyncio.sleep(0.25)
                        return await dev.status()

                status = await asyncio.wait_for(_run(), timeout=10.0)
                if status is not None:
                    self.async_set_updated_data(status)
                return status
            except Exception as err:
                _LOGGER.error("Command %s failed: %s", method_name, err)
                raise

    async def async_set_mute(self, mute: bool) -> None:
        """Software mute using volume 0 and restoring previous level."""
        cur = self.data
        if mute:
            if cur is not None and cur.volume > 0:
                self._saved_mute_vol = cur.volume
            await self.async_cmd("volume", 0)
        else:
            target = self._saved_mute_vol if self._saved_mute_vol is not None else 15
            self._saved_mute_vol = None
            await self.async_cmd("volume", target)

    async def async_set_night_mode(self, enable: bool) -> None:
        """Enable or disable Night Mode safely without affecting USB power."""
        if enable:
            cur = self.data
            if cur is not None:
                light_info = parse_light_info(cur.light_effect)
                self._saved_night = {
                    "volume": cur.volume,
                    "eq_index": cur.eq_selected_index,
                    "eq_gains": list(cur.eq_gains) if cur.eq_gains else None,
                    "light_is_on": light_info["is_on"],
                    "light_effect_idx": light_info["effect_idx"],
                    "light_brightness": light_info["brightness"],
                }
            else:
                self._saved_night = {}

            async with self._lock:
                async def _night_on() -> Status:
                    async with ES300(self.host, self.port) as dev:
                        await dev.light_switch(False)
                        await asyncio.sleep(0.15)
                        await dev.volume(0)
                        await asyncio.sleep(0.25)
                        return await dev.status()

                status = await asyncio.wait_for(_night_on(), timeout=10.0)
                self.night_mode = True
                await self._async_save_night_state()
                if status is not None:
                    self.async_set_updated_data(status)
        else:
            saved = self._saved_night
            if self.data is None:
                _LOGGER.warning(
                    "Speaker is offline; clearing Night Mode flag without overwriting unknown state"
                )
                self.night_mode = False
                self._saved_night = {}
                await self._async_save_night_state()
                self.async_update_listeners()
                return

            async with self._lock:
                async def _night_off() -> Status:
                    async with ES300(self.host, self.port) as dev:
                        if saved:
                            if saved.get("volume") is not None:
                                await dev.volume(int(saved["volume"]))
                                await asyncio.sleep(0.15)
                            if (
                                saved.get("eq_index") == EqPreset.CUSTOMIZED
                                and saved.get("eq_gains")
                            ):
                                await dev.eq_custom(tuple(saved["eq_gains"]))
                                await asyncio.sleep(0.15)
                            elif saved.get("eq_index") is not None:
                                await dev.eq_preset(EqPreset(saved["eq_index"]))
                                await asyncio.sleep(0.15)
                            if saved.get("light_is_on", True):
                                await dev.light_switch(True)
                                await asyncio.sleep(0.15)
                                eff_idx = saved.get("light_effect_idx")
                                if eff_idx in (1, 2, 3):
                                    await dev.light_effect(LightEffect(eff_idx))
                                    await asyncio.sleep(0.15)
                                br = saved.get("light_brightness")
                                if isinstance(br, int) and 0 <= br <= 100:
                                    await dev.brightness(br)
                        await asyncio.sleep(0.25)
                        return await dev.status()

                status = await asyncio.wait_for(_night_off(), timeout=12.0)
                self.night_mode = False
                self._saved_night = {}
                await self._async_save_night_state()
                if status is not None:
                    self.async_set_updated_data(status)
