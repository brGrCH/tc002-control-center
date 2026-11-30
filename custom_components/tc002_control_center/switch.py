"""Expose app rotation switches, notifications and indicator automation."""

from copy import deepcopy
from datetime import timedelta

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError

from .client import AwtrixError
from .entity import configure_entity
from .indicators import parse_indicators
from .localization import localize
from .model import InvalidLayout
from .rotation import InvalidRotation
from .runtime import RevisionConflict
from .schedule import InvalidSchedule

SCAN_INTERVAL = timedelta(seconds=5)


async def async_setup_entry(hass, entry, async_add_entities):
    runtime = entry.runtime_data
    registered = set()

    @callback
    def refresh():
        apps = [("app", key, record["published"]["name"]) for key, record in runtime.records.items() if record["published"]]
        warnings = [("warning", key, item["layout"]["name"]) for key, item in runtime.warnings.items()]
        indicators = [("indicator", str(number), f"Indikator {number}") for number in range(1, 4)]
        entities = []
        for kind, key, label in (*apps, *warnings, *indicators):
            if (kind, key) not in registered:
                registered.add((kind, key))
                entities.append(ClockSwitch(runtime, kind, key, label))
        if entities:
            async_add_entities(entities)

    runtime.entity_listing_changed = refresh
    entry.async_on_unload(lambda: setattr(runtime, "entity_listing_changed", None))
    refresh()


class ClockSwitch(SwitchEntity):
    def __init__(self, runtime, kind, key, label):
        self.runtime, self.kind, self.key = runtime, kind, key
        configure_entity(self, runtime, f"{kind}-{key}", label)

    @property
    def available(self):
        return self.is_on is not None

    @property
    def is_on(self):
        runtime = self.runtime
        if self.kind == "warning":
            return runtime.warnings.get(self.key, {}).get("enabled")
        if self.kind == "app":
            if not runtime.records.get(self.key, {}).get("published"):
                return None
            row = next((row for row in runtime.inventory if row["name"] == self.key), {})
            return runtime._schedule_visibility.get(self.key, row.get("enabled"))
        if config := runtime.plan.get("indicators", {}).get(self.key):
            return config["enabled"]
        rows = parse_indicators(runtime.device.get("indicators"))
        return rows[int(self.key) - 1]["on"] if rows else None

    async def async_turn_on(self, **kwargs):
        await self._set(True)

    async def async_turn_off(self, **kwargs):
        await self._set(False)

    async def _set(self, enabled):
        runtime = self.runtime
        language = getattr(runtime.hass.config, "language", "")
        try:
            if self.kind == "warning":
                if self.key not in runtime.warnings:
                    raise HomeAssistantError(localize("Benachrichtigung nicht verfügbar.", language))
                warning = runtime.warnings[self.key] | {"enabled": enabled}
                await runtime._edit_warning(self.key, runtime.warning_revision, warning)
            elif self.kind == "app":
                await runtime.async_set_visibility(self.key, enabled)
            elif self.key in runtime.plan.get("indicators", {}):
                plan = deepcopy(runtime.plan)
                plan["indicators"][self.key]["enabled"] = enabled
                await runtime.async_save_plan(plan, runtime.plan_revision)
            else:
                await runtime.async_edit_indicator({"indicator": int(self.key), "power": enabled})
        except (AwtrixError, InvalidLayout, InvalidRotation, InvalidSchedule, RevisionConflict, OSError) as err:
            raise HomeAssistantError(localize(str(err), language)) from err
        self.async_write_ha_state()
