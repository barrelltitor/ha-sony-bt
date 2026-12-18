"""Show the receiver's volume on its front-panel scale."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .avrcp import panel_steps
from .const import CONF_ADDRESS, CONF_PANEL_MAX, DEFAULT_PANEL_MAX, DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    """Add one volume sensor."""
    listener = entry.runtime_data
    device = DeviceInfo(
        identifiers={(DOMAIN, entry.data[CONF_ADDRESS])},
        name=entry.title,
        manufacturer="Sony",
    )
    maximum = entry.data.get(CONF_PANEL_MAX) or DEFAULT_PANEL_MAX
    async_add_entities([SonyVolumeSensor(listener, device, entry.entry_id, maximum)])


class SonyVolumeSensor(SensorEntity):
    """A read-only entity driven by the AVRCP listener."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:speaker"
    _attr_translation_key = "volume"

    def __init__(self, listener, device: DeviceInfo, entry_id: str, panel_max: int):
        self._listener = listener
        self._panel_max = panel_max
        self._attr_device_info = device
        self._attr_unique_id = f"{entry_id}_volume"

    async def async_added_to_hass(self):
        """Subscribe to updates so remote changes appear immediately."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self._listener.signal, self.async_write_ha_state)
        )

    @property
    def available(self):
        return self._listener.value is not None

    @property
    def native_value(self):
        raw = self._listener.value
        if raw is None:
            return None
        return panel_steps(raw, self._panel_max)
