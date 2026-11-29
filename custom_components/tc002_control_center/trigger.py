"""Automation trigger for one selected TC002 input."""

import probatio

from homeassistant.const import CONF_OPTIONS
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.trigger import Trigger

from .inputs import GESTURES, INPUT_SIGNAL

CONFIG_SCHEMA = probatio.Schema({
    probatio.Required(CONF_OPTIONS): {probatio.Required("gesture"): probatio.In(GESTURES)},
})


class ClockInputTrigger(Trigger):
    """Fire for an individual button press or direction of rotation."""

    @classmethod
    async def async_validate_config(cls, hass, config):
        return CONFIG_SCHEMA(config)

    def __init__(self, hass, config):
        super().__init__(hass, config)
        self._gesture = config.options["gesture"]

    async def async_attach_runner(self, run_action, did_not_trigger=None):
        @callback
        def async_receive(data):
            if data["gesture"] == self._gesture:
                run_action(data, "TC002-Eingabe")

        return async_dispatcher_connect(self._hass, INPUT_SIGNAL, async_receive)


async def async_get_triggers(hass):
    return {"input": ClockInputTrigger}
