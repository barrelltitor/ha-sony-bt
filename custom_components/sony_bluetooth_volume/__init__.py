"""Keep a read-only AVRCP subscription open for each configured Sony device."""
from __future__ import annotations

import asyncio
from contextlib import aclosing
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .avrcp import VolumeReadError, volumes
from .const import CONF_ADDRESS

_LOGGER = logging.getLogger(__name__)
_PLATFORMS = [Platform.SENSOR]


class VolumeListener:
    """Retain the latest sample only while its connection is healthy."""

    def __init__(self, hass: HomeAssistant, entry_id: str, address: str) -> None:
        self.hass = hass
        self.address = address
        self.signal = f"sony_bluetooth_volume_update_{entry_id}"
        self.value: int | None = None

    def _publish(self, value: int | None) -> None:
        if self.value != value:
            self.value = value
            async_dispatcher_send(self.hass, self.signal)

    async def run(self) -> None:
        delay = 2
        while True:
            try:
                async with aclosing(volumes(self.address)) as stream:
                    async for volume in stream:
                        delay = 2
                        self._publish(volume)
            except (OSError, VolumeReadError) as err:
                _LOGGER.debug("Sony volume connection unavailable: %s", err)
            finally:
                self._publish(None)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up sensors and a managed background Bluetooth subscription."""
    listener = VolumeListener(hass, entry.entry_id, entry.data[CONF_ADDRESS])
    entry.runtime_data = listener
    await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)
    task = entry.async_create_background_task(hass, listener.run(), f"sony_bluetooth_volume_{entry.entry_id}")
    entry.async_on_unload(task.cancel)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove sensors; HA cancels the subscription on successful unload."""
    return await hass.config_entries.async_unload_platforms(entry, _PLATFORMS)
