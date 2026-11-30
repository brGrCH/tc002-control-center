"""Describe physical TC002 inputs in Home Assistant's activity history."""

from homeassistant.components.logbook import LOGBOOK_ENTRY_MESSAGE, LOGBOOK_ENTRY_NAME
from homeassistant.core import callback

from .const import DOMAIN, EVENT_INPUT_ACTION
from .localization import localize


@callback
def async_describe_events(hass, async_describe_event):
    """Register the event that supplies the service call's origin."""
    @callback
    def describe(_event):
        return {LOGBOOK_ENTRY_NAME: "Ulanzi TC002",
                LOGBOOK_ENTRY_MESSAGE: localize("hat eine Aktion ausgelöst", hass.config.language)}

    async_describe_event(DOMAIN, EVENT_INPUT_ACTION, describe)
