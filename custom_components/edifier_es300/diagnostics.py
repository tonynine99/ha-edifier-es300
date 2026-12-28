from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import EdifierES300Coordinator

async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator: EdifierES300Coordinator = hass.data[DOMAIN][entry.entry_id]
    data = coordinator.data
    status_dict: Any = None
    if data is not None:
        status_dict = asdict(data) if is_dataclass(data) else str(data)

    return {
        "entry_data": {
            "host": entry.data.get("host"),
            "port": entry.data.get("port"),
        },
        "last_update_success": coordinator.last_update_success,
        "night_mode": coordinator.night_mode,
        "speaker_status": status_dict,
    }
