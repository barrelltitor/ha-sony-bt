"""Expose the receiver's reported volume and optional calibrated panel level."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .avrcp import RAW_MAX, panel_steps
from .const import CONF_ADDRESS, CONF_PANEL_MAX, DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    """Add the percent sensor and the optional panel sensor."""
    listener = entry.runtime_data
    device = DeviceInfo(
        identifiers={(DOMAIN, entry.data[CONF_ADDRESS])},
        name=entry.title,
        manufacturer="Sony",
    )
    entities = [SonyVolumeSensor(listener, device, entry.entry_id)]
    if maximum := entry.data.get(CONF_PANEL_MAX):
        entities.append(SonyVolumeSensor(listener, device, entry.entry_id, maximum))
    async_add_entities(entities)


class SonyVolumeSensor(SensorEntity):
    """A read-only entity driven by the AVRCP listener."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:speaker"

    def __init__(self, listener, device: DeviceInfo, entry_id: str, panel_max: int = 0):
        self._listener = listener
        self._panel_max = panel_max
        self._attr_device_info = device
        self._attr_translation_key = "panel_volume" if panel_max else "volume"
        self._attr_unique_id = f"{entry_id}_{self._attr_translation_key}"
        if not panel_max:
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_suggested_display_precision = 0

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
        if self._panel_max:
            return panel_steps(raw, self._panel_max)
        return round(raw * 100 / RAW_MAX, 2)

    @property
    def extra_state_attributes(self):
        raw = self._listener.value
        if raw is None or self._panel_max:
            return {}
        return {"volume_level": raw / RAW_MAX, "avrcp_raw": raw}
