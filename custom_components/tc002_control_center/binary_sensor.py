"""Expose the native rotation state to Home Assistant."""

from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity

from .entity import configure_entity

SCAN_INTERVAL = timedelta(seconds=5)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ClockRotation(entry.runtime_data)])


class ClockRotation(BinarySensorEntity):
    def __init__(self, runtime):
        self.runtime = runtime
        configure_entity(self, runtime, "rotation", "Rotation aktiv")

    @property
    def is_on(self):
        return self.runtime._settings.get("autoTransition")
