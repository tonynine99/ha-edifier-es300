from __future__ import annotations

import os
import struct
import zlib

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

from .const import CONF_HOST, CONF_PORT, DEFAULT_PORT, DOMAIN
from .coordinator import EdifierES300Coordinator

PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.SENSOR,
    Platform.BUTTON,
]

_ICON_TAG = b"es300_v2"


def _in_rounded_rect(
    x: float, y: float, x0: float, y0: float, x1: float, y1: float, rad: float
) -> bool:
    cx = min(max(x, x0 + rad), x1 - rad)
    cy = min(max(y, y0 + rad), y1 - rad)
    return (x - cx) ** 2 + (y - cy) ** 2 <= rad**2


def _build_brand_png(path: str, size: int) -> None:
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as f:
            if _ICON_TAG in f.read():
                return

    w = h = size
    rows: list[bytes] = []
    for y in range(h):
        row = bytearray([0])
        ny = y / h
        for x in range(w):
            nx = x / w
            r = g = b = a = 0

            # Мягкое тёплое свечение (ambient light) под колонкой
            if 0.14 <= nx <= 0.86 and 0.77 <= ny <= 0.84:
                dy = abs(ny - 0.785) / 0.055
                dx = max(0.0, abs(nx - 0.5) - 0.30) / 0.06
                glow = max(0.0, 1.0 - (dy**2 + dx**2))
                if glow > 0:
                    r, g, b, a = 245, 185, 95, int(210 * glow)

            # Основной скруглённый корпус Edifier ES300 (чёрная кожа)
            if _in_rounded_rect(nx, ny, 0.07, 0.21, 0.93, 0.78, 0.055):
                r, g, b, a = 32, 33, 36, 255
                if ny < 0.235:
                    r, g, b = 56, 58, 63

                # Внутренняя рамка фасада
                if _in_rounded_rect(nx, ny, 0.105, 0.245, 0.895, 0.745, 0.03):
                    r, g, b = 22, 23, 25

                    # Нижняя металлическая планка цвета шампань
                    if 0.675 <= ny <= 0.735:
                        weave = ((x // 2) + (y // 2)) % 2
                        r, g, b = (212, 198, 172) if weave == 0 else (188, 173, 148)
                        if ny < 0.683:
                            r, g, b = 15, 15, 17

                    # Плетёная решётка динамиков
                    elif 0.255 <= ny < 0.675:
                        weave = ((x // 2) + (y // 2)) % 2
                        r, g, b = (44, 45, 49) if weave == 0 else (28, 29, 32)

                        # Круглый фирменный шильдик Edifier справа сверху
                        dist_badge = ((nx - 0.805) ** 2 + (ny - 0.355) ** 2) ** 0.5
                        if dist_badge <= 0.046:
                            if dist_badge > 0.039:
                                r, g, b = 155, 142, 120
                            else:
                                r, g, b = 216, 202, 176
                                bx = (nx - 0.805) / 0.039
                                by = (ny - 0.355) / 0.039
                                if -0.35 <= bx <= 0.35 and (
                                    abs(by + 0.38) <= 0.12
                                    or abs(by) <= 0.11
                                    or abs(by - 0.38) <= 0.12
                                    or (bx <= -0.16 and abs(by) <= 0.45)
                                ):
                                    r, g, b = 95, 86, 72

            row.extend((r, g, b, a))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack("!IIBBBBB", w, h, 8, 6, 0, 0, 0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"tEXt", _ICON_TAG)
            + chunk(b"IEND", b"")
        )


def _ensure_brand_icons(base_dir: str) -> None:
    _build_brand_png(os.path.join(base_dir, "icon.png"), 256)
    _build_brand_png(os.path.join(base_dir, "icon@2x.png"), 512)
    _build_brand_png(os.path.join(base_dir, "logo.png"), 256)
    _build_brand_png(os.path.join(base_dir, "logo@2x.png"), 512)
    brand_dir = os.path.join(base_dir, "brand")
    _build_brand_png(os.path.join(brand_dir, "icon.png"), 256)
    _build_brand_png(os.path.join(brand_dir, "icon@2x.png"), 512)
    _build_brand_png(os.path.join(brand_dir, "logo.png"), 256)
    _build_brand_png(os.path.join(brand_dir, "logo@2x.png"), 512)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Ensure brand icons exist before entry setup."""
    await hass.async_add_executor_job(_ensure_brand_icons, os.path.dirname(__file__))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Edifier ES300 from a config entry."""
    await hass.async_add_executor_job(_ensure_brand_icons, os.path.dirname(__file__))
    host = entry.data[CONF_HOST]
    port = entry.data.get(CONF_PORT, DEFAULT_PORT)

    coordinator = EdifierES300Coordinator(hass, host, port, entry.entry_id)
    await coordinator.async_load_night_state()
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
