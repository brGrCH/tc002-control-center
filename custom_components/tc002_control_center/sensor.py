"""Expose the current app and notification for Home Assistant automations."""

from datetime import timedelta

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers import entity_registry

from .const import DOMAIN
from .entity import configure_entity

SCAN_INTERVAL = timedelta(seconds=5)


async def async_setup_entry(hass, entry, async_add_entities):
    runtime = entry.runtime_data
    uid = entry.data.get("uid") or entry.entry_id
    registry = entity_registry.async_get(hass)
    if retired := registry.async_get_entity_id("sensor", DOMAIN, f"{uid}-rotation_profile"):
        registry.async_remove(retired)
    async_add_entities([ClockStatus(runtime, "current_app", "Aktuelle App"),
                        ClockStatus(runtime, "notification", "Aktive Benachrichtigung")])


class ClockStatus(SensorEntity):
    def __init__(self, runtime, key, label):
        self.runtime, self.key = runtime, key
        configure_entity(self, runtime, key, label)

    @property
    def native_value(self):
        runtime = self.runtime
        if self.key == "notification":
            key = runtime._showing_warning
            warning = runtime.warnings.get(key)
            if warning and runtime._current_app(runtime._broker_connected()) == key:
                return warning["layout"]["name"]
            return None
        key = runtime._mqtt_active if runtime.online is not False else None
        key = key or runtime.device.get("currentApp")
        if row := next((row for row in runtime.inventory if row["name"] == key), None):
            return runtime._published_app_name(row)
        return key or None
