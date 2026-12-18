"""Configure a Sony amplifier by its Bluetooth Classic address."""
from __future__ import annotations

from contextlib import aclosing
import re

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME

from .avrcp import VolumeReadError, volumes
from .const import CONF_ADDRESS, CONF_PANEL_MAX, DEFAULT_PANEL_MAX, DOMAIN

_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}")
_SCHEMA = vol.Schema({
    vol.Required(CONF_NAME, default="Sony soundbar"): str,
    vol.Required(CONF_ADDRESS): str,
    vol.Optional(CONF_PANEL_MAX, default=DEFAULT_PANEL_MAX): vol.All(
        vol.Coerce(int), vol.Range(min=1, max=127)
    ),
})


class SonyVolumeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Check that the local adapter can read the specified device."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Show the form and prove direct readback before adding the sensors."""
        errors = {}
        values = {}
        if user_input is not None:
            values = dict(user_input)
            address = values[CONF_ADDRESS].strip().upper().replace("-", ":")
            if not _ADDRESS.fullmatch(address):
                errors[CONF_ADDRESS] = "invalid_address"
            else:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                try:
                    async with aclosing(volumes(address)) as stream:
                        await anext(stream)
                except (OSError, VolumeReadError):
                    errors["base"] = "cannot_connect"
                else:
                    values[CONF_ADDRESS] = address
                    title = values[CONF_NAME].strip() or "Sony soundbar"
                    return self.async_create_entry(title=title, data=values)

        return self.async_show_form(
            step_id="user", data_schema=self.add_suggested_values_to_schema(_SCHEMA, values), errors=errors,
        )
