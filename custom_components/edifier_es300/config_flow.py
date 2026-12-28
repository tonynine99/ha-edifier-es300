from __future__ import annotations

import asyncio
from typing import Any
import voluptuous as vol

from edifier_es300 import ES300
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_HOST, CONF_PORT, DEFAULT_PORT, DOMAIN


async def _test_connection(host: str, port: int) -> bool:
    """Verify TCP connection to Edifier ES300."""
    try:
        async def _check():
            async with ES300(host, port) as dev:
                return await dev.status()

        status = await asyncio.wait_for(_check(), timeout=6.0)
        return status is not None
    except Exception:
        return False


class EdifierES300ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow for Edifier ES300."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered: dict[str, tuple[str, int]] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        try:
            speakers = await asyncio.wait_for(
                ES300.discover(seconds=2.5), timeout=4.0
            )
            for sp in speakers:
                label = f"{sp.name} ({sp.host}:{sp.port})"
                self._discovered[label] = (sp.host, sp.port)
        except Exception:
            self._discovered = {}

        if self._discovered:
            return await self.async_step_pick()
        return await self.async_step_manual()

    async def async_step_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            choice = user_input["speaker"]
            if choice == "manual":
                return await self.async_step_manual()
            host, port = self._discovered[choice]
            await self.async_set_unique_id(f"{host}:{port}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Edifier ES300 ({host})",
                data={CONF_HOST: host, CONF_PORT: port},
            )

        options = {k: k for k in self._discovered}
        options["manual"] = "Enter IP address manually"
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema({vol.Required("speaker"): vol.In(options)}),
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input.get(CONF_PORT, DEFAULT_PORT))
            if await _test_connection(host, port):
                await self.async_set_unique_id(f"{host}:{port}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Edifier ES300 ({host})",
                    data={CONF_HOST: host, CONF_PORT: port},
                )
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST): str,
                    vol.Optional(CONF_PORT, default=DEFAULT_PORT): int,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> EdifierES300OptionsFlow:
        return EdifierES300OptionsFlow()


class EdifierES300OptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for updating IP address and port (HA 2026 standard)."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input.get(CONF_PORT, DEFAULT_PORT))
            if await _test_connection(host, port):
                self.hass.config_entries.async_update_entry(
                    self.config_entry, data={CONF_HOST: host, CONF_PORT: port}
                )
                return self.async_create_entry(title="", data={})
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_HOST, default=self.config_entry.data.get(CONF_HOST, "")
                    ): str,
                    vol.Optional(
                        CONF_PORT,
                        default=self.config_entry.data.get(CONF_PORT, DEFAULT_PORT),
                    ): int,
                }
            ),
            errors=errors,
        )
