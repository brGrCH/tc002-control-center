"""Persist editor state and synchronise published apps with one clock."""

import asyncio
from collections import deque
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import logging
from math import ceil
from time import monotonic
from uuid import uuid4

from homeassistant.components import mqtt
from homeassistant.core import Context, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_change, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .client import AwtrixError
from .app_settings import configurable, config_path, config_values, normalize_config, prepare_patch
from .backup import BackupManager
from .chart_history import ChartHistory
from .charts import CHART_WINDOWS, chart_keys, display_colors
from .const import DOMAIN, EVENT_INPUT_ACTION, NAVIGATION_OWNED
from .diagnose import ClockDiagnostics
from .indicators import indicator_off, indicator_on, indicator_target, parse_indicators, valid_effect, visible_color
from .inputs import ENTITY_ACTIONS, INPUT_SIGNAL, ROTARY_MODES, STEP_AXES, TURN_ACTIONS, InputDecoder, normalize_bindings
from .icon_pixels import MAX_LIBRARY_ICONS, normalize_bitmap
from .app_data import AppData, supports as supports_app_data
from .inputs import normalize_profiles
from .localization import localize
from .model import ENTITY_ID, HEIGHT, WIDTH, InvalidLayout, TEST_SECONDS, apply_palette, build_payload, compare_condition, entity_ids, normalize_document, normalize_palettes
from .rotation import TIMING_FIELDS, InvalidRotation, app_row, display_app, reorder_payload, rotation_rows, timing_patch
from .schedule import (
    DEFAULT_POWER_CONTROL, InvalidSchedule, default_plan, due_changes, from_device, normalize_plan,
    next_window_start, power_target, sensor_target, to_device, visibility_target, weekly_targets,
)
from .template_collection import TC002_PALETTE
from .templates import (
    BUILTIN_TEMPLATES, MAX_TEMPLATES, apply_choices, bundled_template, from_document, normalize_file,
    prepare_file, source_matches, template_previews, template_summaries,
)
from .warnings import (
    SOUND_NAME, SLICE_SECONDS, TONE_PRESETS, channel_allowed, delivery_status, evaluate as evaluate_warning,
    normalize_sound, normalize_warning, sound_payload, warning_layout, SPEECH,
)

_LOGGER = logging.getLogger(__name__)
MAX_TIMER_MINUTES = 120
TIMER_INPUT_INTERVAL = 0.075
TIMER_EDIT_SECONDS = 4
TIMER_VIEW_LEASE_MS = 6000


def _timer_layout(label):
    """Keep the timer on the native pixel grid regardless of the firmware font setting."""
    return {
        "version": 1, "backgroundColor": "#000000", "regions": [
            {"id": "heading", "box": [2, 1, 48, 6], "text": "Timer", "color": "#C4D4E5",
             "font": "matrix-light6", "align": "center", "scroll": "static", "textCase": "asTyped"},
            {"id": "reading", "box": [2, 8, 48, 7], "text": label, "color": "#FFFFFF",
             "font": "matrix-chunky6x", "align": "center", "scroll": "static", "textCase": "asTyped"},
        ],
    }


class RevisionConflict(ValueError):
    """Another browser has changed the saved draft."""


def _resolve_name(value, names, label):
    """Prefer stable IDs and accept unambiguous human-readable names."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidLayout(f"Wähle eine {label} per Name oder Automations-ID.")
    value = value.strip()
    if value in names:
        return value
    matches = [key for key, title in names.items() if title.casefold() == value.casefold()]
    if not matches:
        raise InvalidLayout(f"{label} «{value}» wurde nicht gefunden.")
    if len(matches) > 1:
        raise InvalidLayout(f"{label} «{value}» ist mehrdeutig. Verwende die Automations-ID aus der Kontrollzentrale.")
    return matches[0]


class ClockRuntime:
    """Keep all local writes and device mutations sequential for one clock."""

    def __init__(self, hass, entry, client) -> None:
        self.hass = hass
        self.entry = entry
        self.client = client
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}", private=True, atomic_writes=True)
        self.diagnostics = ClockDiagnostics(hass, entry.entry_id)
        self.backup = BackupManager(self)
        self.history = ChartHistory(hass)
        self.app_data = AppData(hass)
        self.records = {}
        self.apps_version = uuid4().hex
        self.templates = {}
        self.icons = {}
        self.plan = default_plan()
        self.plan_revision = 0
        self.warnings = {}
        self.warning_revision = 0
        self.input_bindings = {}
        self.input_revision = 0
        self.profiles = {"inputs": {}, "active_inputs": ""}
        self.palettes = {}
        self._timed = {}
        self._resume_retired_pause = False
        self._timed_cancel = None
        self._timer_feedback = None
        self._timer_view_changed = asyncio.Event()
        self._timer_view_job = None
        self._timer_app = None
        self._timer_return_app = None
        self.entity_listing_changed = None
        self._input_decoder = InputDecoder()
        self._input_recent = deque(maxlen=8)
        self._input_queue = deque(maxlen=16)
        self._input_job = None
        self._rotary_mode = 0
        self._rotary_until = 0
        self._unmute_volume = 40
        self._warning_states = {}
        self._showing_warning = None
        self._warning_until = 0
        self._warning_switch_after = 0
        self._warning_retry_after = 0
        self._audio_retry_after = 0
        self._warning_task = None
        self._applied = {}
        self._schedule_visibility = {}
        self._mode = "fixed"
        self._last_brightness = None
        self.device = {}
        self.inventory = []
        self.error = None
        self.online = None
        self._mqtt_active = None
        self._page_app = None
        self._page_started = 0
        self._page_number = 0
        self._settings = {}
        self._transitions = []
        self._check_settings_after = 0
        self._lock = asyncio.Lock()
        self._sent = {}
        self._state_listener = None
        self._timer = None
        self._power_timer = None
        self._power_deadline = None
        self._unsubscribers = []
        self._stopped = False
        self._refresh_task = None
        self._test_allowed_after = 0

    async def async_start(self) -> None:
        await self.diagnostics.async_start()
        await self.backup.async_start()
        saved = await self.store.async_load() or {}
        self.records = saved.get("apps", {})
        self.templates = saved.get("templates", {})
        self.icons = saved.get("icons", {})
        self.plan = self.plan | saved.get("plan", {})
        self.plan_revision = saved.get("plan_revision", 0)
        self.warnings = saved.get("warnings", {})
        self.warning_revision = saved.get("warning_revision", 0)
        self.input_bindings = normalize_bindings(saved.get("input_bindings", {}), restore=True)
        self.input_revision = saved.get("input_revision", 0)
        self.profiles = normalize_profiles(saved.get("profiles", {}))
        self.palettes = normalize_palettes(saved.get("palettes", {}))
        timed = dict(saved.get("timed_controls", {}))
        self._resume_retired_pause = type(timed.pop("pause_until", None)) in (int, float)
        self._timed = timed
        self._warning_states = saved.get("warning_states", {})
        self._applied = saved.get("plan_applied", {})
        self._schedule_visibility = saved.get("schedule_visibility", {})
        self._mode = saved.get("brightness_mode", "fixed")
        self._last_brightness = saved.get("last_brightness")
        self._watch_entities()
        self.diagnostics.observe("broker", "connected" if self._broker_connected() else "offline")
        self._unsubscribers.append(mqtt.async_subscribe_connection_status(self.hass, self._broker_status))
        prefix = self.entry.data["prefix"]
        for topic, handler in (("state/buttons/+", self._button_input), ("event/knob", self._knob_input),
                               ("availability", self._availability), ("state/device", self._telemetry),
                               ("state/apps/active", self._active_app)):
            unsubscribe = await mqtt.async_subscribe(self.hass, f"{prefix}/{topic}", handler)
            self._unsubscribers.append(unsubscribe)
        self._unsubscribers.append(async_track_time_interval(self.hass, self._tick, timedelta(seconds=20)))
        self._unsubscribers.append(async_track_time_change(self.hass, self._tick, second=0))
        self._unsubscribers.append(async_track_time_interval(self.hass, self._warning_tick, timedelta(seconds=1)))
        self._unsubscribers.append(async_track_time_interval(self.hass, self._page_tick, timedelta(seconds=1)))
        self._schedule_timed_control()
        if self._timed.get("timer_until") is not None:
            self._wake_timer_view()
        self._tick(None)

    async def async_stop(self) -> None:
        self._stopped = True
        if self._timed_cancel:
            self._timed_cancel()
            self._timed_cancel = None
        for unsubscribe in self._unsubscribers:
            unsubscribe()
        if self._state_listener:
            self._state_listener()
        if self._timer:
            self._timer()
        if self._power_timer:
            self._power_timer()
        tasks = [task for task in (self._refresh_task, self._warning_task, self._input_job, self._timer_view_job)
                 if task and not task.done()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        # Let an in-flight command finish before entry removal can update the clock.
        async with self._lock:
            try:
                await self.diagnostics.async_stop()
            except OSError:
                _LOGGER.error("TC002 could not persist the connection history")

    @callback
    def _broker_status(self, connected) -> None:
        self.diagnostics.observe("broker", "connected" if connected else "offline")
        if not connected:
            self.online = None
            self._mqtt_active = None
            self._input_decoder.reconnect(expect_snapshot=False)
            self._clear_pending_inputs()
            self.diagnostics.observe("clock_mqtt", "unknown")
            return
        self._tick(None)

    @callback
    def _availability(self, message) -> None:
        if message.payload in ("online", "offline"):
            if not message.retain or message.payload == "offline":
                self._input_decoder.reconnect()
                self._clear_pending_inputs()
            self.online = message.payload == "online"
            self.diagnostics.observe("clock_mqtt", "connected" if self.online else "offline")
            if self.online:
                self._warning_retry_after = 0
                self._audio_retry_after = 0
                self._warning_tick(None)
                self._tick(None)

    @callback
    def _button_input(self, message) -> None:
        if message.retain or self._stopped:
            return
        event = self._input_decoder.button(message.topic.rsplit("/", 1)[-1], message.payload)
        if event and self.online is not False:
            self._receive_input(*event)

    @callback
    def _knob_input(self, message) -> None:
        if message.retain or self._stopped or self.online is False:
            return
        if event := self._input_decoder.turn(message.payload):
            self._receive_input(*event)

    @callback
    def _receive_input(self, gesture, steps) -> None:
        event = {"gesture": gesture, "steps": steps}
        async_dispatcher_send(self.hass, INPUT_SIGNAL, event)
        binding = self.input_bindings.get(gesture)
        result = event | {"at": datetime.now(timezone.utc).isoformat(),
                          "action": binding["action"] if binding else "none", "status": "received"}
        self._input_recent.appendleft(result)
        if not binding:
            return
        if self.backup.pending:
            result["status"] = "skipped"
            return
        if gesture in ("clockwise", "counterclockwise") and binding["action"] in TURN_ACTIONS and self._input_queue:
            last_gesture, last_binding, last_row = self._input_queue[-1]
            if last_gesture == gesture and last_binding == binding:
                maximum = MAX_TIMER_MINUTES if binding["action"] in ("timer_longer", "timer_shorter") else 100
                last_row["command_steps"] = min(maximum, last_row.get("command_steps", last_row["steps"]) + steps)
                result["status"] = "merged"
                return
        if len(self._input_queue) >= self._input_queue.maxlen:
            result["status"] = "skipped"
            return
        result["status"] = "pending"
        self._input_queue.append((gesture, binding, result))
        if not self._input_job or self._input_job.done():
            self._input_job = self.entry.async_create_background_task(
                self.hass, self._run_input_actions(), f"{DOMAIN} physical inputs",
            )

    @callback
    def _clear_pending_inputs(self) -> None:
        self._rotary_mode = 0
        self._rotary_until = 0
        self._timer_feedback = None
        self._timer_view_changed.set()
        while self._input_queue:
            _, _, row = self._input_queue.popleft()
            row["status"] = "skipped"

    async def _run_input_actions(self) -> None:
        while self._input_queue:
            gesture, binding, row = self._input_queue.popleft()
            if self.online is False or self.backup.pending or self.input_bindings.get(gesture) != binding:
                row["status"] = "skipped"
                continue
            try:
                await self._execute_input(binding, row.get("command_steps", row["steps"]), row)
            except (AwtrixError, HomeAssistantError, InvalidLayout, InvalidRotation, InvalidSchedule, OSError) as err:
                row["status"], row["error"] = "failed", str(err)
                if isinstance(err, AwtrixError):
                    self.diagnostics.command_error(f"input/{binding['action']}", err)
                _LOGGER.debug("TC002 input %s failed: %s", gesture, err)
            else:
                row["status"] = "done"

    async def _execute_input(self, binding, steps, activity=None) -> None:
        action, target = binding["action"], binding["target"]
        if action == "sequence":
            results = [{"action": item["action"], "status": "pending"} for item in binding["actions"]]
            if activity is not None:
                activity["sequence"] = results
            for index, (item, result) in enumerate(zip(binding["actions"], results, strict=True)):
                if self._stopped:
                    for skipped in results[index:]:
                        skipped["status"] = "skipped"
                    return
                result["status"] = "failed"
                try:
                    await self._execute_input(item, steps)
                except Exception:
                    for skipped in results[index + 1:]:
                        skipped["status"] = "skipped"
                    raise
                result["status"] = "done"
            return
        if action in ("timer_start_stop", "timer_longer", "timer_shorter"):
            await self.async_kitchen_timer(action, steps)
            return
        if action == "cycle_knob":
            self._rotary_mode = (self._active_rotary_mode() + 1) % len(ROTARY_MODES)
            self._rotary_until = monotonic() + 5
            return
        if action in ("turn_forward", "turn_back"):
            mode = self._active_rotary_mode()
            backwards = action == "turn_back"
            action = (("previous", "dimmer", "quieter") if backwards else ("next", "brighter", "louder"))[mode]
            if mode:
                self._rotary_until = monotonic() + 5
        if action in ENTITY_ACTIONS:
            data = {"entity_id": target}
            if action in ("dim_light", "brighten_light"):
                data["brightness_step_pct"] = min(100, steps * 5) * (-1 if action == "dim_light" else 1)
            service = "toggle" if action == "toggle_entity" else "turn_on"
            context = Context()
            self.hass.bus.async_fire(EVENT_INPUT_ACTION, {"entity_id": target}, context=context)
            await self.hass.services.async_call(target.split(".", 1)[0], service, data, blocking=True, context=context)
            return
        if action in ("app", "fix_app"):
            await self.async_show_app(target, fix=action == "fix_app")
            return
        if action == "resume":
            await self.async_resume_rotation()
            return
        if action == "ack_alert":
            if self._showing_warning and monotonic() < self._warning_until:
                await self.async_ack_warning(self._showing_warning, allow_inactive=True)
            return
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            match action:
                case "display":
                    power = self.device.get("matrixPower")
                    if type(power) is not bool:
                        raise AwtrixError("protocol", "Der Display-Zustand ist derzeit unbekannt.")
                    await self._set_power(not power)
                case "next" | "previous":
                    await self._step_rotation(action, steps)
                case "stop_alert":
                    await self.client.request("POST", "audio/stop", {"group": "alert"})
                case "mute":
                    await self._read_settings()
                    value = self._settings.get("volume")
                    if type(value) is not int:
                        raise AwtrixError("protocol", "Die aktuelle Lautstärke ist unbekannt.")
                    await self._patch_settings({"volume": 0 if value else self._unmute_volume})
                    if value:
                        self._unmute_volume = value
                case "brighter" | "dimmer" | "louder" | "quieter":
                    await self._read_settings()
                    field = STEP_AXES[action]
                    is_brightness = field == "brightness"
                    value = self._settings.get(field)
                    if type(value) is not int:
                        raise AwtrixError("protocol", "Die aktuelle Helligkeit oder Lautstärke ist unbekannt.")
                    percent = from_device(value) if is_brightness else value
                    delta = min(steps, 50) * (2 if steps < 3 else 5) * (1 if action in ("brighter", "louder") else -1)
                    target = max(0, min(100, percent + delta))
                    if is_brightness:
                        await self._set_brightness(to_device(target))
                        if self._mode == "sensor":
                            before = self._mode, self._last_brightness
                            self._mode, self._last_brightness = "fixed", None
                            try:
                                await self._write(self.records)
                            except OSError:
                                self._mode, self._last_brightness = before
                                raise
                    elif target != value:
                        await self._patch_settings({field: target})

    def _active_rotary_mode(self):
        return self._rotary_mode if monotonic() < self._rotary_until else 0

    async def _step_rotation(self, direction, steps):
        if steps <= 1:
            await self.client.request("POST", f"apps/{direction}")
            return
        await self._read_inventory()
        names = [row["name"] for row in rotation_rows(self._rotation_inventory()) if row.get("inLoop")]
        active = self.device.get("currentApp")
        if active not in names or len(set(names)) != len(names):
            await self.client.request("POST", f"apps/{direction}")
            return
        signed = steps if direction == "next" else -steps
        destination = names[(names.index(active) + signed) % len(names)]
        if destination != active:
            await self.client.request("PUT", "apps/active", {"name": destination})

    async def async_save_inputs(self, raw, revision) -> dict:
        bindings = normalize_bindings(raw)
        async with self._lock:
            self._ensure_active()
            if revision != self.input_revision:
                raise RevisionConflict("Die Tastenbelegung wurde inzwischen geändert. Lade den aktuellen Stand.")
            previous = self.input_bindings, self.input_revision, self.profiles
            self.input_bindings, self.input_revision = bindings, revision + 1
            if profile := self.profiles["active_inputs"]:
                self.profiles = self.profiles | {"inputs": self.profiles["inputs"] | {profile: bindings}}
            try:
                await self._write(self.records)
            except OSError:
                self.input_bindings, self.input_revision, self.profiles = previous
                raise
        return self.get_state()

    async def async_palette(self, key, palette):
        if not isinstance(key, str):
            raise InvalidLayout("Gib dem Farbstil einen Namen.")
        name = key.strip()
        async with self._lock:
            self._ensure_active()
            previous = self.palettes
            if palette:
                self.palettes = normalize_palettes(previous | {name: palette})
            else:
                self.palettes = {key: value for key, value in previous.items() if key != name}
            try:
                await self._write(self.records)
            except OSError:
                self.palettes = previous
                raise
        self._tick(None)
        return self.get_state()

    async def async_profile(self, operation, name) -> dict:
        name = name.strip()
        if operation not in ("save", "apply", "delete") or not 1 <= len(name) <= 40:
            raise InvalidLayout("Gib einen gültigen Profilnamen ein.")
        async with self._lock:
            self._ensure_active()
            values = self.profiles["inputs"]
            if operation != "save" and name not in values:
                raise InvalidLayout("Das Profil ist nicht mehr vorhanden.")
            if operation == "save" and name not in values and len(values) >= 12:
                raise InvalidLayout("Speichere bis zu zwölf Profile pro Bereich.")
            previous = self.profiles, self.input_bindings, self.input_revision
            if operation == "delete":
                active = self.profiles["active_inputs"]
                self.profiles = {"inputs": {key: value for key, value in values.items() if key != name},
                                 "active_inputs": "" if active == name else active}
            else:
                if operation == "apply":
                    self.input_bindings = deepcopy(values[name])
                    self.input_revision += 1
                self.profiles = self.profiles | {"active_inputs": name, "inputs": values | {name: deepcopy(self.input_bindings)}}
            try:
                await self._write(self.records)
            except OSError:
                self.profiles, self.input_bindings, self.input_revision = previous
                raise
        return self.get_state()

    async def async_set_input_navigation(self, blocked, expected) -> dict:
        if type(blocked) is not bool or type(expected) is not bool:
            raise InvalidLayout("Wähle zuerst einen gültigen Modus für die Standardbedienung.")
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self._read_settings()
            current = self._settings.get("blockNavigation")
            if type(current) is not bool:
                raise AwtrixError("unsupported", "Diese Firmware bietet keine globale Sperre der Eingaben.")
            if current != expected:
                raise RevisionConflict("Die Standardbedienung wurde inzwischen geändert. Prüfe die aktuelle Einstellung.")
            if current != blocked:
                await self._patch_settings({"blockNavigation": blocked})
        return self.get_state()

    @callback
    def _telemetry(self, message) -> None:
        try:
            device = json.loads(message.payload)
        except (ValueError, TypeError):
            return
        if isinstance(device, dict) and device.get("uid") == self.entry.data["uid"]:
            self.device = device

    @callback
    def _active_app(self, message) -> None:
        if isinstance(message.payload, str):
            self._mqtt_active = message.payload
            self._page_tick(None)

    def _update_page(self):
        current = self._mqtt_active if self.online is not False and self._broker_connected() else None
        current = current or self.device.get("currentApp")
        record = self.records.get(current)
        layout = record.get("published") if record else None
        pages = layout.get("pages") if layout else None
        key = current if pages else None
        now = monotonic()
        previous = (self._page_app, self._page_number)
        if key != self._page_app:
            self._page_app = key
            self._page_started = now
        self._page_number = min(len(pages), int((now - self._page_started) // layout["page_interval"])) if pages else 0
        return previous != (self._page_app, self._page_number)

    @callback
    def _page_tick(self, _now):
        if not self._stopped and self._update_page():
            if self._refresh_task and not self._refresh_task.done():
                if self._timer is None:
                    self._timer = async_call_later(self.hass, 0.75, self._after_change)
            else:
                self._tick(None)

    def _app_page(self, document, key=None):
        pages = document.get("pages", [])
        position = min(self._page_number, len(pages)) if key == self._page_app and key is not None else 0
        previous = document if position == 0 else pages[position - 1]
        duration = document["duration"]
        if (rule := document.get("duration_when")) and compare_condition(rule, self._reading(rule["entity"])):
            duration = rule["seconds"]
        if pages:
            duration = max(duration, document["page_interval"] * (len(pages) + 1))
        return previous | {"name": document["name"], "duration": duration,
                           "palette": document.get("palette", "")}

    @callback
    def _watch_entities(self) -> None:
        if self._state_listener:
            self._state_listener()
            self._state_listener = None
        entities = set()
        for record in self.records.values():
            if record["published"] and not record.get("operation"):
                entities.update(entity_ids(record["published"]))
        if self.plan["sensor"]["entity"]:
            entities.add(self.plan["sensor"]["entity"])
        power_control = self.plan.get("power_control", DEFAULT_POWER_CONTROL)
        if power_control["mode"] != "schedule":
            entities.add(power_control["entity"])
        entities.update(condition["entity"] for rule in self.plan.get("visibility_rules", [])
                        for condition in rule["conditions"])
        entities.update(rule["entity"] for config in self.plan.get("indicators", {}).values()
                        if config["enabled"] for rule in config["rules"])
        for warning in self.warnings.values():
            if warning["enabled"]:
                entities.add(warning["entity"])
                entities.update(item["entity"] for item in warning.get("conditions", []))
                if warning.get("display_timing", {}).get("mode") != "off":
                    entities.update(entity_ids(warning["layout"]))
        if entities:
            self._state_listener = async_track_state_change_event(self.hass, entities, self._entity_changed)

    @callback
    def _entity_changed(self, _event) -> None:
        self._warning_tick(None)
        if not self._stopped and self._timer is None:
            self._timer = async_call_later(self.hass, 0.75, self._after_change)

    @callback
    def _after_change(self, _now) -> None:
        self._timer = None
        if self._refresh_task and not self._refresh_task.done():
            self._entity_changed(None)
        else:
            self._tick(None)

    @callback
    def _tick(self, _now) -> None:
        if self._stopped or (self._refresh_task and not self._refresh_task.done()):
            return
        self._refresh_task = self.entry.async_create_background_task(self.hass, self._sync(), f"{DOMAIN} sync")

    @callback
    def _warning_tick(self, _now) -> None:
        if self._stopped or self.backup.pending or not (self.warnings or self._showing_warning):
            return
        if self._warning_task and not self._warning_task.done():
            return
        self._warning_task = self.entry.async_create_background_task(
            self.hass, self._run_warnings(), f"{DOMAIN} warnings",
        )

    def _reading(self, entity_id):
        state = self.hass.states.get(entity_id)
        if state is None:
            return None
        return (state.state, str(state.attributes.get("unit_of_measurement") or ""))

    def _attribute_reading(self, entity, attribute):
        state = self.hass.states.get(entity)
        if state is None:
            return None
        value = state.attributes.get(attribute)
        if attribute == "media_title" and not value:
            value = state.attributes.get("media_channel")
        if not isinstance(value, (str, int, float, bool)):
            return None
        unit_field = {
            "temperature": "temperature_unit", "apparent_temperature": "temperature_unit",
            "wind_speed": "wind_speed_unit", "pressure": "pressure_unit",
            "visibility": "visibility_unit", "precipitation": "precipitation_unit",
        }.get(attribute, f"{attribute}_unit")
        unit = "%" if attribute in ("humidity", "battery_level", "precipitation_probability") else state.attributes.get(unit_field, "")
        return str(value), str(unit or "")

    @staticmethod
    def _layout_feeds(document):
        return {(region["entity"], region["attribute"]) for region in document["regions"]
                if region.get("attribute") and supports_app_data(region["entity"], region["attribute"])}

    async def async_layout_payload(self, document, *, test=False, palettes=None):
        lookup = self.palettes if palettes is None else palettes
        document = apply_palette(document, lookup.get(document.get("palette")))
        series, feeds = await asyncio.gather(self.history.async_series(chart_keys(document)),
                                             self.app_data.async_values(self._layout_feeds(document)))
        return build_payload(document, self._reading, series=series, test=test, display_settings=self._settings,
                             read_attribute=lambda entity, attribute: feeds.get((entity, attribute))
                             if (entity, attribute) in feeds else self._attribute_reading(entity, attribute))

    async def async_chart_preview(self, queries):
        self._ensure_active(allow_backup=True)
        if not isinstance(queries, list) or len(queries) > 16:
            raise InvalidLayout("Die Auswahl für die Diagrammvorschau ist ungültig.")
        keys = set()
        feeds = set()
        for query in queries:
            if not isinstance(query, dict):
                raise InvalidLayout("Die Auswahl für die Diagrammvorschau ist ungültig.")
            entity, window, columns = query.get("entity"), query.get("window"), query.get("columns")
            if not isinstance(entity, str) or len(entity) > 255 or not ENTITY_ID.fullmatch(entity):
                raise InvalidLayout("Wähle eine Entität und einen Zeitraum für das Diagramm.")
            if isinstance(window, str) and supports_app_data(entity, window):
                feeds.add((entity, window))
                continue
            if type(window) is not int or window not in (0, *CHART_WINDOWS):
                raise InvalidLayout("Wähle eine Entität und einen Zeitraum für das Diagramm.")
            if columns is not None:
                if type(columns) is not int or not 1 <= columns <= 52 or not window:
                    raise InvalidLayout("Die Auswahl für die Diagrammvorschau ist ungültig.")
                keys.add((entity, window, columns))
            else:
                keys.add((entity, window))
        series = await self.history.async_series(keys)
        special = await self.app_data.async_values(feeds)
        return {"/".join(map(str, key)): data for key, data in series.items()} | {
            f"{entity}/{attribute}": {"status": "ready", "value": reading[0], "unit": reading[1]}
            if reading else {"status": "unavailable"} for (entity, attribute), reading in special.items()
        }

    async def _read_clock(self) -> None:
        try:
            device = await self.client.request("GET", "device")
            if not isinstance(device, dict) or device.get("uid") != self.entry.data["uid"]:
                raise AwtrixError("wrong_device", "Unter dieser Adresse antwortet eine andere Uhr.")
        except AwtrixError as err:
            if err.code in ("offline", "wrong_device", "auth", "protocol"):
                self.diagnostics.observe("http", err.code)
            raise
        self.device = device
        self.diagnostics.observe("http", "connected")

    def _ensure_active(self, *, allow_backup=False) -> None:
        if self._stopped:
            raise AwtrixError("unloaded", "Die Kontrollzentrale wird gerade neu geladen.")
        if self.backup.pending and not allow_backup:
            raise AwtrixError("restore_pending", "Schliesse zuerst die unterbrochene Wiederherstellung ab.")

    async def _read_inventory(self) -> None:
        apps = await self.client.request("GET", "apps")
        if not isinstance(apps, list) or any(not isinstance(app, dict) or not isinstance(app.get("name"), str)
                                             for app in apps):
            raise AwtrixError("protocol", "Die Uhr hat keine gültige App-Liste gesendet.")
        self.inventory = [app for app in apps if app["name"] != self._timer_app]

    def _pushed_app_present(self, key) -> bool:
        present = False
        for row in self.inventory:
            if row["name"] != key or row.get("present") is False:
                continue
            if type(row.get("present", True)) is not bool or row.get("origin") not in ("pushed", "script", "builtin", "module"):
                raise AwtrixError("protocol", "Die Uhr meldet für diese App keine eindeutige Herkunft.")
            if row["origin"] != "pushed":
                raise AwtrixError("app_collision", "Diese App-ID ist bereits durch eine andere App auf der Uhr belegt.")
            present = True
        return present

    async def _put_pushed_app(self, key, payload, *, sync=False) -> bool:
        if not sync:
            await self._read_inventory()
        present = self._pushed_app_present(key)
        if sync and present and self._sent.get(key) == payload:
            return False
        await self.client.request("PUT", f"apps/pushed/{key}", payload)
        return True

    async def _remove_pushed_app(self, key) -> None:
        await self._read_inventory()
        if not self._pushed_app_present(key):
            return
        # AWTRIX serves pushed apps and scripts through the same HTTP DELETE route.
        missing = None
        try:
            await self.client.request("DELETE", f"apps/{key}")
        except AwtrixError as err:
            if err.status != 404:
                raise
            missing = err
        await self._read_inventory()
        if self._pushed_app_present(key):
            if missing is not None:
                raise missing
            raise AwtrixError("protocol", "Die Uhr hat die Löschung der App nicht bestätigt.")

    async def _read_settings(self) -> None:
        settings = await self.client.request("GET", "settings")
        if not isinstance(settings, dict) or type(settings.get("autoTransition")) is not bool:
            raise AwtrixError("protocol", "Die Uhr hat keine gültigen Rotationseinstellungen gesendet.")
        self._settings = settings

    def _configurable_app(self, name, *, builtin_only=False):
        for row in self.inventory:
            if row["name"] == name and configurable(row) and (not builtin_only or row["origin"] == "builtin"):
                return row
        raise InvalidLayout("Diese App bietet auf der Uhr keine bearbeitbaren Einstellungen an.")

    async def _read_app_config(self, row):
        return normalize_config(await self.client.request("GET", config_path(row)), row)

    async def async_app_config(self, name):
        async with self._lock:
            self._ensure_active(allow_backup=True)
            await self._read_clock()
            await self._read_inventory()
            return await self._read_app_config(self._configurable_app(name))

    async def async_save_app_config(self, name, changes, expected):
        if not changes or changes.keys() != expected.keys():
            raise InvalidLayout("Lade die App-Einstellungen neu und wähle eine Änderung.")
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self._read_inventory()
            row = self._configurable_app(name)
            config = await self._read_app_config(row)
            patch = prepare_patch(config, changes)
            current = config_values(config)
            if any(current[key] != expected[key] and current[key] != changes[key] for key in changes):
                raise RevisionConflict("Eine App-Einstellung wurde inzwischen geändert. Lade die Werte neu.")
            if not patch:
                return config
            reply = await self.client.request("PATCH", config_path(row), patch)
            result = await self._read_app_config(row)
            if row["origin"] == "script" and reply.get("error") is not None:
                result["restart_error"] = True
            self.error = None
            return result

    async def _read_transitions(self) -> None:
        capabilities = await self.client.request("GET", "capabilities")
        options = capabilities.get("transitions") if isinstance(capabilities, dict) else None
        if not isinstance(options, list) or any(not isinstance(option, str) for option in options):
            raise AwtrixError("protocol", "Die Uhr hat keine gültige Übergangsliste gesendet.")
        self._transitions = options

    async def _patch_settings(self, fields: dict) -> None:
        previous_lock = self._settings.get("blockNavigation")
        reply = await self.client.request("PATCH", "settings", fields)
        self._settings = reply if isinstance(reply, dict) and "autoTransition" in reply else self._settings | fields
        if isinstance(previous_lock, bool) and "blockNavigation" in fields and previous_lock != fields["blockNavigation"]:
            # Only claim a lock this entry actually enabled on the clock.
            self.hass.config_entries.async_update_entry(
                self.entry, options={**self.entry.options, NAVIGATION_OWNED: fields["blockNavigation"] is True},
            )

    async def _sync(self, *, manual=False) -> None:
        if not self._stopped and not self.backup.pending and self.online is not False:
            documents = [self._app_page(record["published"], key) for key, record in self.records.items()
                         if record["published"] and not record.get("operation")]
            histories = set().union(*(chart_keys(document) for document in documents))
            feeds = set().union(*(self._layout_feeds(document) for document in documents))
            # The locked phase builds from the current document, so concurrent edits stay authoritative.
            if histories or feeds:
                await asyncio.gather(self.history.async_series(set(sorted(histories)[:96])),
                                     self.app_data.async_values(feeds))
        async with self._lock:
            if self._stopped:
                return
            try:
                await self._read_clock()
                await self._read_inventory()
            except AwtrixError as err:
                self._record_error(err, "sync")
                return
            if self.backup.pending:
                return
            self.error = None
            self._update_page()
            try:
                await self._finish_timed_controls()
            except AwtrixError as err:
                self._record_error(err, "timed_controls")
            except OSError:
                _LOGGER.error("TC002 could not save the timed controls")
            present = {app["name"] for app in self.inventory if app.get("present", True)}
            if manual or self._mode == "sensor" or monotonic() >= self._check_settings_after:
                self._check_settings_after = monotonic() + 20
                try:
                    await self._read_settings()
                    if not self._transitions:
                        await self._read_transitions()
                except AwtrixError as err:
                    self._record_error(err, "settings")
            did_push = False
            restored = 0
            for key, record in self.records.items():
                operation = record.get("operation")
                if operation:
                    try:
                        if operation == "publish":
                            await self._finish_publish(key, record)
                            restored += key not in present
                        elif operation == "delete":
                            await self._finish_delete(key)
                        did_push = True
                    except AwtrixError as err:
                        self._record_error(err, operation)
                        if err.code == "offline":
                            break
                    except InvalidLayout as err:
                        self.error = {"code": "invalid_layout", "message": str(err)}
                    except OSError:
                        self.error = {"code": "storage", "message": "Die offene App-Übertragung konnte nicht gespeichert werden."}
                        self.diagnostics.add_event("storage_issue", operation=operation)
                    continue
                if not record["published"]:
                    continue
                try:
                    payload = await self.async_layout_payload(self._app_page(record["published"], key))
                    if not await self._put_pushed_app(key, payload, sync=True):
                        continue
                except InvalidLayout as err:
                    self.error = {"code": "invalid_layout", "message": str(err)}
                except AwtrixError as err:
                    self._record_error(err, "restore_app")
                    if err.code == "offline":
                        break
                else:
                    self._sent[key] = payload
                    did_push = True
                    restored += key not in present
            self.diagnostics.record_restored(restored)
            if did_push:
                try:
                    await self._read_inventory()
                except AwtrixError as err:
                    self._record_error(err, "sync")
            if self.error is None or self.error['code'] != 'offline':
                try:
                    await self._apply_plan(dt_util.as_local(datetime.now(timezone.utc)))
                except (AwtrixError, OSError) as err:
                    if isinstance(err, AwtrixError):
                        self._record_error(err, "plan")
                    else:
                        _LOGGER.error("TC002 could not persist the schedule and visibility state")
                        self.error = {"code": "storage", "message": "Zeitpläne und App-Sichtbarkeit konnten nicht gespeichert werden."}
                        self.diagnostics.add_event("storage_issue")
                        return
            if self.error is None and (manual or self.diagnostics.recovery_pending) and (self.warnings or self._showing_warning):
                self._warning_retry_after = self._audio_retry_after = 0
                try:
                    await self._update_warnings()
                except OSError:
                    self.error = {"code": "storage", "message": "Der Benachrichtigungsstatus konnte nicht gespeichert werden."}
                    self.diagnostics.add_event("storage_issue", operation="warnings")
            if self.error is None or self.error["code"] != "offline":
                await self._apply_indicator_rules()
            if self.error is None:
                self.diagnostics.finish_sync(manual=manual)

    async def async_sync_now(self) -> dict:
        self._ensure_active()
        await self._sync(manual=True)
        return self.get_state()

    def _record_error(self, err: AwtrixError, operation="warnings") -> None:
        self.error = {"code": err.code, "message": str(err)}
        self.diagnostics.command_error(operation, err)
        _LOGGER.debug("TC002 %s: %s", err.code, err)

    async def _write(self, records: dict) -> None:
        await self.store.async_save({"apps": records, "templates": self.templates, "icons": self.icons,
                                     "plan": self.plan, "plan_revision": self.plan_revision,
                                     "plan_applied": self._applied, "schedule_visibility": self._schedule_visibility,
                                     "brightness_mode": self._mode,
                                     "last_brightness": self._last_brightness, "warnings": self.warnings,
                                     "warning_revision": self.warning_revision, "warning_states": self._warning_states,
                                     "input_bindings": self.input_bindings, "input_revision": self.input_revision,
                                     "profiles": self.profiles, "timed_controls": self._timed, "palettes": self.palettes})
        if records is not self.records:
            self.apps_version = uuid4().hex
            self.records = records
        if self.entity_listing_changed:
            self.entity_listing_changed()

    def _sensor_target(self):
        config = self.plan["sensor"]
        reading = self._reading(config["entity"]) if config["entity"] else None
        return sensor_target(reading[0], config) if reading else None

    async def _set_power(self, power: bool) -> None:
        if self.device.get("matrixPower") is not power:
            await self.client.request("PATCH", "display", {"power": power})
            self.device = self.device | {"matrixPower": power}

    async def _set_brightness(self, value: int) -> None:
        if self._settings.get("brightness") != value:
            await self._patch_settings({"brightness": value})

    def _visibility_rules(self):
        rules = {rule["app"]: rule for rule in self.plan.get("visibility_rules", [])}
        for key, record in self.records.items():
            if key not in rules and record.get("published") and (entity := record["published"].get("hide_when_zero")):
                rules[key] = {"app": key, "mode": "hide_when", "match": "all", "conditions": [
                    {"entity": entity, "operator": operator, "threshold": "0"} for operator in ("at_least", "at_most")
                ]}
        return rules

    async def _store_visibility(self, visibility) -> None:
        """Persist manual intent before the clock may diverge from it."""
        previous = self._schedule_visibility
        if visibility == previous:
            return
        self._schedule_visibility = visibility
        try:
            await self._write(self.records)
        except OSError:
            self._schedule_visibility = previous
            raise

    async def _set_app_enabled(self, row, enabled) -> bool:
        if row.get("enabled") is enabled:
            return False
        await self.client.request("PUT", f'apps/{row["name"]}/enabled', enabled)
        return True

    async def _apply_plan(self, now) -> None:
        """Apply scheduled transitions and reconcile the active app visibility rules."""
        due = due_changes(self.plan["rules"], now)
        control = self.plan.get("power_control", DEFAULT_POWER_CONTROL)
        state = self.hass.states.get(control["entity"]) if control["mode"] != "schedule" else None
        power, deadline = power_target(control, due.get("power"), state, now)
        self._plan_motion_timeout(deadline, now)
        if power is None:
            due.pop("power", None)
        else:
            due["power"] = power
        applied = {key: value for key, value in self._applied.items() if key in due}
        inventory = {row["name"]: row for row in self.inventory if display_app(row)}
        visibility = dict(self._schedule_visibility)
        rules = self._visibility_rules()
        scheduled = {rule["app"] for rule in self.plan["rules"] if rule["kind"] == "app"}
        automatic = scheduled | rules.keys()
        for name in automatic - visibility.keys():
            row = inventory.get(name)
            if row is None or type(row.get("enabled")) is not bool:
                continue
            channel = f"app/{name}"
            marker, value = due.get(channel, (None, True))
            # Older stores retained a schedule marker but lacked the previous switch.
            visibility[name] = True if marker and self._applied.get(channel) == marker and not value else row["enabled"]
        await self._store_visibility(visibility)
        before = (self._applied, self._mode, self._last_brightness, self._schedule_visibility)
        visibility = dict(visibility)
        changes = False
        for name in visibility.keys() - automatic:
            row = inventory.get(name)
            if row is None:
                continue
            try:
                changes |= await self._set_app_enabled(row, visibility[name])
            except AwtrixError as err:
                self._record_error(err, "plan")
                if err.code == "offline":
                    break
            else:
                del visibility[name]
        for channel, (marker, value) in due.items():
            if self.error and self.error["code"] == "offline":
                break
            if channel.startswith("app/") and channel.removeprefix("app/") in rules:
                applied.pop(channel, None)
                continue
            if applied.get(channel) == marker:
                continue
            try:
                match channel:
                    case "power":
                        await self._set_power(value)
                    case "brightness":
                        await self._read_settings()
                        if value == "sensor":
                            self._mode = "sensor"
                            self._last_brightness = self._settings.get("brightness")
                        else:
                            await self._set_brightness(to_device(value))
                            self._mode = "fixed"
                            self._last_brightness = None
                    case "volume" | "alertVolume":
                        await self._patch_settings({channel: value})
                    case _:
                        name = channel.removeprefix("app/")
                        if name not in inventory:
                            continue
                        changes |= await self._set_app_enabled(inventory[name], value)
            except AwtrixError as err:
                self._record_error(err, "plan")
                if err.code == "offline":
                    break
            else:
                applied[channel] = marker

        for name, rule in rules.items():
            if self.error and self.error["code"] == "offline":
                break
            if name not in inventory or name not in visibility:
                continue
            allowed, _ = visibility_target(rule, self._reading, now)
            enabled = visibility[name] and due.get(f"app/{name}", (None, True))[1] and allowed
            try:
                changes |= await self._set_app_enabled(inventory[name], enabled)
            except AwtrixError as err:
                self._record_error(err, "app_visibility_rule")

        self._applied = applied
        self._schedule_visibility = visibility
        try:
            if self._mode == "sensor" and (self.error is None or self.error['code'] != 'offline'):
                actual = self._settings.get("brightness")
                if self._last_brightness is not None and actual != self._last_brightness:
                    self._mode = "fixed"
                    self._last_brightness = None
                else:
                    needed = self._sensor_target()
                    if needed is not None:
                        await self._set_brightness(needed)
                        self._last_brightness = needed
        finally:
            if before != (self._applied, self._mode, self._last_brightness, self._schedule_visibility):
                try:
                    await self._write(self.records)
                except OSError:
                    self._applied, self._mode, self._last_brightness, self._schedule_visibility = before
                    raise
        if changes:
            await self._read_inventory()

    def _plan_motion_timeout(self, deadline, now) -> None:
        if self._power_deadline == deadline:
            return
        if self._power_timer:
            self._power_timer()
        self._power_deadline = deadline
        self._power_timer = (
            async_call_later(self.hass, max(0, (deadline - now).total_seconds()), self._motion_timeout)
            if deadline else None
        )

    @callback
    def _motion_timeout(self, _now) -> None:
        self._power_timer = self._power_deadline = None
        if self._refresh_task and not self._refresh_task.done():
            self._entity_changed(None)
        else:
            self._tick(None)

    async def async_save_plan(self, raw: dict, revision: int) -> dict:
        """Store schedules, visibility and indicator rules with optimistic concurrency."""
        plan = normalize_plan(raw)
        async with self._lock:
            self._ensure_active()
            if revision != self.plan_revision:
                raise RevisionConflict("Zeitpläne oder Regeln wurden inzwischen geändert. Lade den aktuellen Stand.")
            if "visibility_rules" not in raw:
                plan["visibility_rules"] = self.plan.get("visibility_rules", [])
            if "indicators" not in raw:
                plan["indicators"] = self.plan.get("indicators", {})
            before = (self.plan, self.plan_revision, self._mode, self._last_brightness)
            self.plan = plan
            self.plan_revision += 1
            if not plan["sensor"]["entity"]:
                self._mode, self._last_brightness = "fixed", None
            try:
                await self._write(self.records)
            except OSError:
                self.plan, self.plan_revision, self._mode, self._last_brightness = before
                raise
            self._watch_entities()
        self._entity_changed(None)
        return self.get_state()

    async def _apply_indicator_rules(self) -> None:
        """Reconcile automated lights with the fresh native state while holding the clock lock."""
        for number, config in self.plan.get("indicators", {}).items():
            if not config["enabled"]:
                continue
            rows = parse_indicators(self.device.get("indicators"))
            if not rows:
                return
            current = rows[int(number) - 1]
            payload, _ = indicator_target(config, self._reading)
            if payload is None:
                if not current["on"]:
                    continue
                payload = indicator_off(current)
            elif current == {"on": True, **payload}:
                continue
            try:
                await self._write_indicator(number, payload)
            except AwtrixError as err:
                self._record_error(err, "indicator_rule")
                if err.code == "offline":
                    break

    async def _write_indicator(self, number, payload) -> None:
        await self.client.request("PUT", f"indicators/{number}", payload)
        await self._read_clock()
        verified = parse_indicators(self.device.get("indicators"))
        power = payload["color"] is not None
        if not verified or verified[int(number) - 1]["on"] != power or (
            power and verified[int(number) - 1] != {"on": True, **payload}
        ):
            raise AwtrixError("protocol", "Die Uhr hat die Änderung nicht eindeutig bestätigt.")

    async def async_edit_indicator(self, fields: dict) -> dict:
        """Update a native indicator without touching apps, schedules or the other lights."""
        number, power = fields.get("indicator"), fields.get("power")
        if (fields.keys() - {"indicator", "power", "color", "effect", "period"}
                or type(number) is not int or not 1 <= number <= 3 or type(power) is not bool):
            raise InvalidLayout("Wähle einen der drei Indikatoren und seinen Schaltzustand.")
        effect, period = fields.get("effect", "steady"), fields.get("period", 500)
        if not valid_effect(effect, period):
            raise InvalidLayout("Wähle einen gültigen Indikatoreffekt und eine Dauer von 1 bis 65535 ms.")
        color = fields.get("color")
        if color is not None and not visible_color(color):
            raise InvalidLayout("Wähle für den Indikator eine sichtbare Farbe im Format #RRGGBB.")
        async with self._lock:
            self._ensure_active()
            if self.plan.get("indicators", {}).get(str(number), {}).get("enabled"):
                raise InvalidLayout("Stelle den Indikator auf manuell, um ihn direkt zu steuern.")
            await self._read_clock()
            rows = parse_indicators(self.device.get("indicators"))
            if not rows:
                raise AwtrixError("protocol", "Die Uhr meldet keine gültigen Indikatorzustände.")
            current = rows[number - 1]
            if power:
                selected = color or (current["color"] if current["color"] != "#000000" else "#FFFFFF")
                payload = indicator_on(selected, effect, period)
            else:
                payload = indicator_off(current)
            await self._write_indicator(number, payload)
            return self.get_state()

    async def async_edit_display(self, fields: dict) -> dict:
        """Change one clock control until the next scheduled transition."""
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            if fields.keys() == {"power"} and type(fields["power"]) is bool:
                await self._set_power(fields["power"])
                return self.get_state()
            if fields.keys() in ({"volume"}, {"alertVolume"}):
                field, value = next(iter(fields.items()))
                if type(value) is not int or not 0 <= value <= 100:
                    raise InvalidLayout("Die Lautstärke muss zwischen 0 und 100 % liegen.")
                await self._patch_settings({field: value})
                return self.get_state()
            if fields.keys() != {"brightness"}:
                raise InvalidSchedule("Wähle eine gültige Display- oder Helligkeitseinstellung aus.")
            await self._read_settings()
            value = fields["brightness"]
            if value == "sensor":
                if not self.plan["sensor"]["entity"]:
                    raise InvalidSchedule("Speichere zuerst die Auswahl des Helligkeitssensors.")
                needed = self._sensor_target()
                if needed is not None:
                    await self._set_brightness(needed)
                self._mode, self._last_brightness = "sensor", self._settings.get("brightness")
            else:
                await self._set_brightness(to_device(value))
                self._mode, self._last_brightness = "fixed", None
            await self._write(self.records)
            return self.get_state()

    def _broker_connected(self) -> bool:
        try:
            return mqtt.is_connected(self.hass)
        except KeyError:
            return False

    def _current_app(self, broker_connected: bool):
        if self._showing_warning and monotonic() < self._warning_until:
            return self._showing_warning
        if broker_connected and self.online is not False and self._mqtt_active is not None:
            return self._mqtt_active
        return self.device.get("currentApp")

    def get_state(self, apps_version=None) -> dict:
        broker_connected = self._broker_connected()
        active = self._current_app(broker_connected)
        local_now = dt_util.as_local(datetime.now(timezone.utc))
        weekly = weekly_targets([rule for rule in self.plan["rules"] if rule["kind"] != "app"], local_now)
        scheduled_power = weekly.get("power")
        due_power = (scheduled_power["marker"], scheduled_power["value"]) if scheduled_power else None
        control = self.plan.get("power_control", DEFAULT_POWER_CONTROL)
        sensor = self.hass.states.get(control["entity"]) if control["mode"] != "schedule" else None
        power, motion_deadline = power_target(control, due_power, sensor, local_now)
        source = None
        scheduled = control["mode"] == "schedule" or (due_power is not None and not due_power[1])
        if power and self._applied.get("power") == power[0] and type(self.device.get("matrixPower")) is bool:
            source = "manual" if self.device["matrixPower"] != power[1] else (
                "schedule" if scheduled else control["mode"])
        automation = {}
        for channel, target in weekly.items():
            if channel == "power" and not scheduled:
                continue
            if channel == "power":
                matches = source == "schedule"
                known = type(self.device.get("matrixPower")) is bool
            elif channel == "brightness":
                raw_brightness = self._settings.get("brightness")
                known = raw_brightness is not None
                matches = self._mode == "sensor" if target["value"] == "sensor" else (
                    self._mode == "fixed" and raw_brightness == to_device(target["value"]))
            else:
                known = type(self._settings.get(channel)) is int
                matches = self._settings.get(channel) == target["value"]
            state = "pending"
            marker = power[0] if channel == "power" and power else target["marker"]
            if self._applied.get(channel) == marker and known:
                state = "effective" if matches else "manual"
            automation[channel] = {"rule": target["rule"], "phase": target["phase"], "state": state}
        return {
            **({"apps": self.records} if apps_version != self.apps_version else {}),
            "apps_version": self.apps_version, "online": self.online, "preview_device": self.entry.data.get("uid"),
            "templates": template_summaries(BUILTIN_TEMPLATES | self.templates),
            "broker_connected": broker_connected,
            "mqtt": (self.device.get("mqtt") or {}).get("state"),
            "firmware": self.device.get("version"), "active": active,
            "device_url": getattr(self.client, "base_url", None),
            "clock_face": {"id": self._settings.get("clockFace"), "seconds": self._settings.get("timeShowSeconds")},
            "battery": self.device.get("batteryPercent"), "charging": self.device.get("usbPower"),
            "scroll": self._settings.get("scroll", {}),
            "display_colors": display_colors(self._settings),
            "color_palette": TC002_PALETTE,
            "indicators": parse_indicators(self.device.get("indicators")),
            "indicator_matches": {number: indicator_target(config, self._reading)[1]
                                  for number, config in self.plan.get("indicators", {}).items() if config["enabled"]},
            "rotation": {**{key: self._settings.get(key) for key in TIMING_FIELDS},
                         "running": self._settings.get("autoTransition"), "transitions": self._transitions},
            "profiles": {"inputs": list(self.profiles["inputs"]), "active_inputs": self.profiles["active_inputs"]},
            "palettes": self.palettes,
            "kitchen_timer": {"seconds": self._timed.get("timer_seconds", 300), "until": self._timed.get("timer_until")},
            "timer_view_app": self._timer_app,
            "display": {"power": self.device.get("matrixPower"), "brightness": from_device(self._settings.get("brightness")),
                        "source": source, "automation": automation,
                        "motion_deadline": motion_deadline.isoformat() if motion_deadline else None,
                        "volume": self._settings.get("volume"), "alertVolume": self._settings.get("alertVolume"),
                        "mode": self._mode, "sensor_available": self._sensor_target() is not None},
            "plan": self.plan, "plan_revision": self.plan_revision,
            "warnings": self.warnings, "warning_revision": self.warning_revision,
            "warning_states": self._warning_states,
            "warning_delivery": {key: delivery_status(warning, self._warning_states.get(key, {}), local_now,
                                                     self.device.get("matrixPower"), showing=key == active == self._showing_warning)
                                 for key, warning in self.warnings.items()},
            "controls": {"bindings": self.input_bindings, "revision": self.input_revision,
                         "rotary_mode": ROTARY_MODES[self._active_rotary_mode()],
                         "blocked": self._settings.get("blockNavigation"), "recent": list(self._input_recent)},
            "diagnostics": self.diagnostics.state(),
            "backup": self.backup.state(),
            "inventory": [{"name": item["name"], "origin": item.get("origin"),
                           "inLoop": item.get("inLoop"), "present": item.get("present", True),
                           "enabled": item.get("enabled", item.get("inLoop")), "slot": item.get("slot"),
                           "configurable": configurable(item),
                           "editable": display_app(item), "title": (item.get("meta") or {}).get("name"),
                           "scheduledHidden": item["scheduledHidden"],
                           "visibilityRule": item["visibilityRule"], "ruleHidden": item["ruleHidden"],
                           "ruleUnavailable": item["ruleUnavailable"], "manualEnabled": item["manualEnabled"],
                           "nextShow": next_window_start([rule for rule in self.plan["rules"]
                                                         if rule["kind"] == "app" and rule["app"] == item["name"]],
                                                        local_now) if item["scheduledHidden"] else None}
                          for item in self._rotation_inventory() if item.get("origin") != "module"],
            "error": self.error,
        }

    def _rotation_inventory(self) -> list[dict]:
        now = dt_util.as_local(datetime.now(timezone.utc))
        due = due_changes([rule for rule in self.plan["rules"] if rule["kind"] == "app"], now)
        rules = self._visibility_rules()
        decisions = {name: visibility_target(rule, self._reading, now) for name, rule in rules.items()}
        rotation = []
        for row in self.inventory:
            name = row["name"]
            enabled = row.get("enabled", row.get("inLoop"))
            channel = f"app/{name}"
            marker, in_window = due.get(channel, (None, True))
            managed = name in rules
            manual = self._schedule_visibility.get(name, enabled) if managed else enabled
            permitted, unavailable = decisions.get(name, (True, False))
            scheduled = enabled is False and not in_window and (
                manual is True if managed else self._applied.get(channel) == marker)
            rotation.append(row | {
                "scheduledHidden": scheduled, "visibilityRule": managed, "ruleUnavailable": unavailable,
                "ruleHidden": enabled is False and manual is True and not permitted, "manualEnabled": manual,
            })
        return rotation

    async def async_reorder(self, expected, proposed) -> dict:
        """Apply a confirmed reordering against the clock's current inventory."""
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self._read_inventory()
            inventory = self._rotation_inventory()
            current = [row["name"] for row in rotation_rows(inventory)]
            if current != expected:
                raise RevisionConflict("Die Rotationsliste wurde inzwischen auf der Uhr geändert. Lade sie neu.")
            if proposed == current:
                return self.get_state()
            if self.device.get("scriptingRunning") is False and any(
                row.get("origin") == "script" for row in self.inventory
            ):
                raise InvalidRotation("Skripte der Uhr sind gerade nicht geladen. Versuche es nach dem Start erneut.")
            await self.client.request("PUT", "apps/order", reorder_payload(inventory, proposed))
            await self._read_inventory()
            return self.get_state()

    async def async_set_visibility(self, name, enabled, expected=None) -> dict:
        """Switch a single app without rewriting the clock's order or other switches."""
        if type(enabled) is not bool:
            raise InvalidRotation("Gib an, ob die App in die Rotation gehört.")
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self._read_inventory()
            row = app_row(self.inventory, name)
            rule = self._visibility_rules().get(name)
            if rule:
                manual = self._schedule_visibility.get(name, row.get("enabled"))
                if expected is not None and manual != expected:
                    raise RevisionConflict("Die manuelle Sichtbarkeit dieser App wurde inzwischen geändert.")
                await self._store_visibility(self._schedule_visibility | {name: enabled})
                now = dt_util.as_local(datetime.now(timezone.utc))
                windows = [item for item in self.plan["rules"] if item["kind"] == "app" and item["app"] == name]
                in_window = due_changes(windows, now).get(f"app/{name}", (None, True))[1]
                allowed, _ = visibility_target(rule, self._reading, now)
                try:
                    if await self._set_app_enabled(row, enabled and in_window and allowed):
                        await self._read_inventory()
                except AwtrixError as err:
                    self._record_error(err, "rotation_visibility")
                return self.get_state()
            if expected is not None and row.get("enabled") != expected:
                raise RevisionConflict("Die Sichtbarkeit dieser App wurde inzwischen geändert.")
            await self.client.request("PUT", f"apps/{name}/enabled", enabled)
            if name in self._schedule_visibility or any(rule["kind"] == "app" and rule["app"] == name
                                                        for rule in self.plan["rules"]):
                previous = self._schedule_visibility
                self._schedule_visibility = previous | {name: enabled}
                try:
                    await self._write(self.records)
                except OSError:
                    self._schedule_visibility = previous
                    raise
            await self._read_inventory()
            return self.get_state()

    async def async_show_app(self, name, *, fix: bool) -> dict:
        """Switch to an app with or without pausing the clock's own rotation."""
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self._read_inventory()
            apps = {row["name"]: self._published_app_name(row) for row in self.inventory if display_app(row)}
            name = _resolve_name(name, apps, "App")
            row = app_row(self.inventory, name)
            if not row.get("inLoop"):
                raise InvalidRotation("Die App muss für die Rotation eingeblendet sein.")
            await self._read_settings()
            paused_for_switch = fix and self._settings["autoTransition"]
            if paused_for_switch:
                await self._patch_settings({"autoTransition": False})
            try:
                await self.client.request("PUT", "apps/active", {"name": name})
            except AwtrixError as switch_error:
                if paused_for_switch:
                    try:
                        await self._patch_settings({"autoTransition": True})
                    except AwtrixError as resume_error:
                        raise AwtrixError("partial", "App-Wechsel fehlgeschlagen. Prüfe, ob die Rotation pausiert ist.") from resume_error
                raise switch_error
            if not fix and not self._settings["autoTransition"]:
                try:
                    await self._patch_settings({"autoTransition": True})
                except AwtrixError as err:
                    raise AwtrixError("partial", "App angezeigt. Die Rotation konnte nicht gestartet werden.") from err
            return self.get_state()

    def _published_app_name(self, row) -> str:
        name = row["name"]
        published = self.records.get(name, {}).get("published")
        return (published or {}).get("name") or (row.get("meta") or {}).get("name") or name

    @callback
    def _schedule_timed_control(self) -> None:
        if self._timed_cancel:
            self._timed_cancel()
            self._timed_cancel = None
        if self._stopped:
            return
        now = datetime.now(timezone.utc).timestamp()
        if (deadline := self._timed.get("timer_until")) is not None and deadline > now:
            self._timed_cancel = async_call_later(self.hass, deadline - now, self._timed_control_due)

    @callback
    def _timed_control_due(self, _now) -> None:
        self._timed_cancel = None
        self._tick(None)

    async def _save_timed(self, **changes) -> None:
        previous, self._timed = self._timed, self._timed | changes
        try:
            await self._write(self.records)
        except OSError:
            self._timed = previous
            raise
        self._schedule_timed_control()

    async def _finish_timed_controls(self) -> None:
        now = datetime.now(timezone.utc).timestamp()
        if self._resume_retired_pause:
            await self._patch_settings({"autoTransition": True})
            await self._write(self.records)
            self._resume_retired_pause = False
        if (deadline := self._timed.get("timer_until")) is not None and deadline <= now:
            if self._showing_warning and monotonic() < self._warning_until:
                return
            language = getattr(getattr(self.hass, "config", None), "language", "en")
            await self.client.request("POST", "notifications", {
                "name": "tc002-timer", "layout": _timer_layout(localize("Fertig", language)),
                "durationMs": 5000, "stack": True,
            })
            await self._save_timed(timer_until=None)
            self._timer_view_changed.set()

    async def _show_timer_app(self, label) -> None:
        await self._read_clock()
        if self.device.get("matrixPower") is False:
            return
        current = self.device.get("currentApp")
        if self._timer_app is None:
            await self._read_inventory()
            names = self.records.keys() | {row["name"] for row in self.inventory}
            key = f"tc002-timer-{uuid4().hex[:12]}"
            while key in names:
                key = f"tc002-timer-{uuid4().hex[:12]}"
            self._timer_app, self._timer_return_app = key, current
        # A pushed app updates in place. Its lease removes it if Home Assistant stops updating it.
        await self.client.request("PUT", f"apps/pushed/{self._timer_app}", {
            "layout": _timer_layout(label), "lifetimeMs": TIMER_VIEW_LEASE_MS, "lifetimeExpiry": "remove",
            "durationMs": MAX_TIMER_MINUTES * 60 * 1000 + TIMER_VIEW_LEASE_MS,
        })
        if current != self._timer_app:
            await self.client.request("PUT", "apps/active", {"name": self._timer_app, "fast": True})
            self.device["currentApp"] = self._timer_app

    async def _close_timer_app(self) -> None:
        if self._timer_app is None:
            return
        await self._read_clock()
        if (previous := self._timer_return_app) and self.device.get("currentApp") == self._timer_app:
            try:
                await self.client.request("PUT", "apps/active", {"name": previous, "fast": True})
                self.device["currentApp"] = previous
            except AwtrixError as err:
                if err.status != 404:
                    raise
        try:
            await self.client.request("DELETE", f"apps/{self._timer_app}")
        except AwtrixError as err:
            if err.status != 404:
                raise
        self._timer_app = self._timer_return_app = None

    @callback
    def _wake_timer_view(self) -> None:
        self._timer_view_changed.set()
        if not self._timer_view_job or self._timer_view_job.done():
            self._timer_view_job = self.entry.async_create_background_task(
                self.hass, self._run_timer_view(), f"{DOMAIN} kitchen timer display",
            )

    async def _run_timer_view(self) -> None:
        await asyncio.sleep(TIMER_INPUT_INTERVAL)
        while not self._stopped:
            self._timer_view_changed.clear()
            async with self._lock:
                now = monotonic()
                label, delay = None, 1.0
                expired = False
                if (deadline := self._timed.get("timer_until")) is not None:
                    remaining = deadline - datetime.now(timezone.utc).timestamp()
                    expired = remaining <= 0
                    seconds = max(0, ceil(remaining))
                    minutes, seconds_part = divmod(seconds, 60)
                    label = f"{minutes:02d}:{seconds_part:02d}"
                    if seconds > 0:
                        delay = remaining - seconds + 1
                elif self._timer_feedback and self._timer_feedback[1] > now:
                    label, expires = self._timer_feedback
                    delay = expires - now
                try:
                    if self.online is not False and not self.backup.pending:
                        if label is None:
                            await self._close_timer_app()
                        else:
                            await self._show_timer_app(label)
                            if expired:
                                await self._finish_timed_controls()
                except AwtrixError as err:
                    self.diagnostics.command_error("kitchen_timer", err)
                    _LOGGER.debug("TC002 kitchen timer display failed: %s", err)
                except OSError:
                    _LOGGER.error("TC002 could not save the finished kitchen timer")
                if label is None:
                    self._timer_feedback = None
                    return
            try:
                await asyncio.wait_for(self._timer_view_changed.wait(), max(0.05, delay - (monotonic() - now)))
            except TimeoutError:
                pass
            else:
                await asyncio.sleep(TIMER_INPUT_INTERVAL)

    async def async_kitchen_timer(self, action, steps=1) -> dict:
        async with self._lock:
            self._ensure_active()
            seconds = self._timed.get("timer_seconds", 300)
            active = self._timed.get("timer_until") is not None
            if action == "timer_start_stop":
                await self._read_clock()
                await self._save_timed(timer_until=None if active else datetime.now(timezone.utc).timestamp() + seconds)
            elif not active and action in ("timer_longer", "timer_shorter"):
                delta = min(MAX_TIMER_MINUTES, steps) * 60 * (1 if action == "timer_longer" else -1)
                updated = min(MAX_TIMER_MINUTES * 60, max(60, seconds + delta))
                if updated != seconds:
                    await self._save_timed(timer_seconds=updated)
                seconds = updated
            else:
                return self.get_state()
            if action != "timer_start_stop":
                self._timer_feedback = (f"{seconds // 60} min", monotonic() + TIMER_EDIT_SECONDS)
            elif active:
                language = getattr(getattr(self.hass, "config", None), "language", "en")
                self._timer_feedback = (localize("Stopp", language), monotonic() + 1.5)
            else:
                self._timer_feedback = None
            self._wake_timer_view()
            return self.get_state()

    async def async_resume_rotation(self) -> dict:
        """Resume native rotation without changing the selection or order."""
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self._patch_settings({"autoTransition": True})
            return self.get_state()

    async def async_edit_timing(self, fields) -> dict:
        """Save only the selected global timing fields."""
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self._read_settings()
            if not self._transitions:
                await self._read_transitions()
            patch = timing_patch(fields, self._transitions)
            await self._patch_settings(patch)
            return self.get_state()

    async def _run_warnings(self) -> None:
        async with self._lock:
            if self.backup.pending:
                return
            try:
                await self._update_warnings()
            except OSError:
                _LOGGER.error("TC002 could not persist the notification state")

    async def _update_warnings(self) -> None:
        utc_now = datetime.now(timezone.utc)
        now = utc_now.timestamp()
        local_now = dt_util.as_local(utc_now)
        states = {}
        for key, warning in self.warnings.items():
            status = evaluate_warning(
                warning, self._warning_states.get(key, {}), self._reading(warning["entity"]), now,
                read_entity=self._reading,
            )
            if status:
                states[key] = status
        await self._save_warning_states(states)
        active = sorted(key for key, status in states.items() if "started" in status and not status.get("ended"))
        visual = [key for key in active if channel_allowed(self.warnings[key], "display_timing", local_now)]
        try:
            await self._update_warning_display(visual, states)
            if not visual and monotonic() >= max(self._test_allowed_after, self._warning_retry_after):
                for key, status in states.items():
                    warning = self.warnings[key]
                    if "cleared_at" not in status or not channel_allowed(warning, "display_timing", local_now):
                        continue
                    await self._read_clock()
                    if self.device.get("matrixPower") is False and not warning["wake"]:
                        continue
                    await self.client.request("POST", "notifications", {
                        "text": warning["clear_message"], "durationMs": 3000, "wakeup": warning["wake"], "stack": True,
                    })
                    remaining = {field: value for field, value in status.items() if field != "cleared_at"}
                    updated = self._warning_states | {key: remaining}
                    if not remaining:
                        del updated[key]
                    await self._save_warning_states(updated)
                    break
        except AwtrixError as err:
            self._record_error(err)
            self._warning_retry_after = monotonic() + 4
        audible = [key for key in active if self.warnings[key].get("sound")
                   and states[key].get("sound_played") != self.warnings[key]["sound"]
                   and channel_allowed(self.warnings[key], "sound_timing", local_now)]
        if audible and monotonic() >= self._audio_retry_after:
            try:
                await self._play_pending_warning(min(audible, key=lambda key: (
                    not self.warnings[key].get("urgent", False), states[key]["started"], key,
                )))
            except AwtrixError as err:
                self._record_error(err)
                self._audio_retry_after = monotonic() + 15

    async def _save_warning_states(self, states) -> None:
        if states == self._warning_states:
            return
        previous, self._warning_states = self._warning_states, states
        try:
            await self._write(self.records)
        except OSError:
            self._warning_states = previous
            raise

    async def _update_warning_display(self, active, states) -> None:
        def available():
            visible = [key for key in active if self.device.get("matrixPower") is not False or self.warnings[key]["wake"]]
            return [key for key in visible if self.warnings[key].get("urgent")] or visible

        shown = self._showing_warning
        candidates = available()
        now_mono = monotonic()
        if now_mono < max(self._test_allowed_after, self._warning_retry_after) or (
            shown in candidates and now_mono < self._warning_switch_after
        ):
            return
        if candidates:
            await self._read_clock()
            candidates = available()
        if candidates:
            position = (candidates.index(shown) + 1) % len(candidates) if shown in candidates else 0
            key = candidates[position]
            warning = self.warnings[key]
            layout_payload = await self.async_layout_payload(warning["layout"])
            seconds = SLICE_SECONDS + 2
            if warning["end"] == "duration":
                expires_at = states[key]["started"] + warning["seconds"]
                seconds = min(seconds, expires_at - datetime.now(timezone.utc).timestamp())
                if seconds <= 0:
                    return
            payload = layout_payload | {
                "name": key, "durationMs": max(1, round(seconds * 1000)),
                "wakeup": warning["wake"], "stack": False,
            }
            await self.client.request("POST", "notifications", payload)
            self._showing_warning, self._warning_until = key, monotonic() + seconds
            self._warning_switch_after = self._warning_until - max(0, seconds - SLICE_SECONDS)
        elif shown:
            if monotonic() < self._warning_until:
                await self._read_clock()
                try:
                    await self.client.request("DELETE", f"notifications/{shown}")
                except AwtrixError as err:
                    if err.status != 404:
                        raise
            self._showing_warning, self._warning_until = None, 0

    async def _play_pending_warning(self, key) -> None:
        await self._read_clock()
        audio = await self.client.request("GET", "audio")
        if not isinstance(audio, dict) or not isinstance(audio.get("alert"), dict):
            raise AwtrixError("protocol", "Die Uhr hat keinen gültigen Tonstatus gesendet.")
        if audio["alert"].get("playing") is True:
            return
        sound = self.warnings[key]["sound"]
        try:
            await self.client.request("POST", "audio/play", sound_payload(sound, self.warnings[key].get("speech")))
        except AwtrixError as err:
            if err.status != 404 or sound == SPEECH:
                raise
            self._record_error(err)
        await self._save_warning_states(self._warning_states | {
            key: self._warning_states[key] | {"sound_played": sound},
        })

    async def async_list_sounds(self) -> list[dict]:
        self._ensure_active()
        await self._read_clock()
        melodies, mp3, capabilities = await asyncio.gather(
            self.client.request("GET", "audio/melodies"), self.client.request("GET", "audio/mp3"),
            self.client.request("GET", "capabilities"),
        )
        if not isinstance(melodies, dict) or not isinstance(mp3, dict):
            raise AwtrixError("protocol", "Die Uhr hat keine gültige Tonliste gesendet.")
        audio = capabilities.get("audio") or {} if isinstance(capabilities, dict) else {}
        available = []
        if audio.get("rtttl") is True:
            available = [{"name": key, "label": label, "type": "Signalton"} for key, (label, _) in TONE_PRESETS.items()]
        if audio.get("speech") is True:
            available.insert(0, {"name": SPEECH, "label": "Sprachausgabe (TTS)", "type": "Sprachausgabe"})
        sounds = {}
        for item in melodies.get("melodies", []):
            name = item.get("name", "")
            if item.get("valid") is True and SOUND_NAME.fullmatch(name):
                sounds[name] = "Melodie"
        for group in [mp3, *mp3.get("scripts", [])]:
            for item in group.get("files", []):
                name = item.get("name", "")
                if not name.endswith(".mp3"):
                    continue
                prefix = f'{group["name"]}/' if group is not mp3 else ""
                name = prefix + name.removesuffix(".mp3")
                if SOUND_NAME.fullmatch(name):
                    sounds[name] = "MP3"
        return available + [{"name": name, "label": name, "type": kind}
                            for name, kind in sorted(sounds.items(), key=lambda item: item[0].casefold())]

    async def async_test_sound(self, name, speech=None) -> None:
        name = normalize_sound(name)
        if not name:
            return
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self.client.request("POST", "audio/play", sound_payload(name, speech))

    async def async_save_warning(self, raw, revision) -> dict:
        warning = normalize_warning(raw)
        await self._edit_warning(warning["id"], revision, warning)
        return self.get_state()

    async def async_delete_warning(self, key, revision) -> dict:
        await self._edit_warning(key, revision, None)
        return self.get_state()

    async def _edit_warning(self, key, revision, warning) -> None:
        async with self._lock:
            self._ensure_active()
            if revision != self.warning_revision or (warning is None and key not in self.warnings):
                raise RevisionConflict("Die Benachrichtigungen wurden inzwischen geändert. Lade den aktuellen Stand.")
            previous = self.warnings, self.warning_revision, self._warning_states
            old = self.warnings.get(key, {})
            self.warnings = dict(self.warnings)
            if warning is None:
                del self.warnings[key]
            else:
                self.warnings[key] = warning
            trigger_fields = ("entity", "operator", "threshold", "enabled", "conditions", "match", "clear_threshold", "hold_seconds")
            if warning is None or any(old.get(field) != warning.get(field) for field in trigger_fields):
                self._warning_states = {name: status for name, status in self._warning_states.items() if name != key}
            self.warning_revision += 1
            try:
                await self._write(self.records)
            except OSError:
                self.warnings, self.warning_revision, self._warning_states = previous
                raise
        self._watch_entities()
        self._warning_tick(None)

    async def async_ack_warning(self, key, *, allow_inactive=False) -> dict:
        async with self._lock:
            self._ensure_active()
            if allow_inactive:
                key = _resolve_name(key, {key: warning["layout"]["name"] for key, warning in self.warnings.items()},
                                    "Benachrichtigung")
            status = self._warning_states.get(key)
            if not status or "started" not in status or status.get("ended"):
                if allow_inactive:
                    return self.get_state()
                raise RevisionConflict("Diese Benachrichtigung ist nicht mehr aktiv.")
            previous = self._warning_states
            self._warning_states = previous | {key: status | {"ended": True}}
            try:
                await self._write(self.records)
            except OSError:
                self._warning_states = previous
                raise
        self._warning_tick(None)
        return self.get_state()

    async def async_test_warning(self, raw) -> None:
        if type(raw.get("wake")) is not bool:
            raise InvalidLayout("Wähle das Verhalten bei ausgeschaltetem Display.")
        await self.async_test(warning_layout(raw, preview=True), wake=raw["wake"])

    async def async_send_message(self, text, duration, wake) -> None:
        async with self._lock:
            self._ensure_active()
            await self._read_clock()
            await self.client.request("POST", "notifications", {
                "text": text, "durationMs": duration * 1000, "wakeup": wake, "stack": True,
            })
            self.error = None

    async def async_save(self, document, key=None, revision=0) -> dict:
        draft = normalize_document(document)
        async with self._lock:
            self._ensure_active()
            if key is None:
                key = f"tc2-{uuid4().hex[:24]}"
                record = {"draft": draft, "published": None, "revision": 1}
            else:
                previous = self._assert_revision(key, revision)
                if previous.get("operation") == "delete":
                    raise RevisionConflict("Schliesse zuerst die offene Löschung ab.")
                record = previous | {"draft": draft, "revision": revision + 1}
            await self._write(self.records | {key: record})
            return {"key": key, "record": record}

    def _template(self, key):
        template = self.templates.get(key) or BUILTIN_TEMPLATES.get(key)
        if not template:
            raise InvalidLayout("Diese Vorlage ist nicht mehr verfügbar.")
        return template

    def prepare_layout(self, shared, key=None):
        self._ensure_active()
        source = self._template(key) if key else shared
        prepared = prepare_file(source, self.hass.states.async_all())
        if design := bundled_template(key, source):
            prepared["examples"] = design["examples"]
        return prepared

    def export_layout(self, document, key=None, *, include_entities=False):
        self._ensure_active()
        if key:
            return normalize_file(self._template(key), include_entities=include_entities)
        document = self._portable_palette(document)
        return from_document(document, self.hass.states.get, kind="app", include_entities=include_entities)

    def _portable_palette(self, document):
        if not isinstance(document, dict) or not (palette := self.palettes.get(document.get("palette", ""))):
            return document
        document = apply_palette(normalize_document(document), palette)
        document.pop("palette", None)
        if "pages" in document:
            document["pages"] = [apply_palette(page, palette) for page in document["pages"]]
        return document

    def layout_thumbnails(self):
        return template_previews(BUILTIN_TEMPLATES | self.templates)

    async def async_import_layout(self, shared, choices):
        file, document = apply_choices(shared, choices)
        for binding in file["bindings"]:
            if binding.get("required"):
                state = self.hass.states.get(binding["source"])
                if state is None or not source_matches(binding, state):
                    raise InvalidLayout("Wähle eine verfügbare Entität mit der benötigten Funktion.")
        return await self.async_save(document)

    async def async_save_template(self, document, shared, choices):
        if shared is None:
            file = from_document(self._portable_palette(document), self.hass.states.get, kind="template", include_entities=True)
        else:
            file, _ = apply_choices(shared, choices)
            file["kind"] = "template"
        async with self._lock:
            self._ensure_active()
            if len(self.templates) >= MAX_TEMPLATES:
                raise InvalidLayout("Es sind bereits 50 eigene Vorlagen gespeichert. Entferne eine, um eine weitere anzulegen.")
            key = f"vorlage-{uuid4().hex[:24]}"
            await self._replace_templates(self.templates | {key: file})
        return self.get_state()

    async def _commit_restored_backup(self, snapshot, published_payloads):
        previous_runtime = snapshot.get("runtime", {})
        fields = {
            "templates": snapshot["templates"], "icons": snapshot.get("icons", {}),
            "plan": snapshot["plan"], "warnings": snapshot["warnings"],
            "input_bindings": snapshot["input_bindings"], "plan_revision": self.plan_revision + 1,
            "profiles": snapshot.get("profiles") or {"inputs": {}, "active_inputs": ""},
            "palettes": snapshot.get("palettes", {}),
            "warning_revision": self.warning_revision + 1, "input_revision": self.input_revision + 1,
            "_mode": snapshot["brightness_mode"], "_last_brightness": previous_runtime.get("last_brightness", self._settings.get("brightness")),
            "_applied": previous_runtime.get("plan_applied", {}), "_warning_states": previous_runtime.get("warning_states", {}),
            "_schedule_visibility": snapshot.get("schedule_visibility", {}),
        }
        previous = {name: getattr(self, name) for name in fields}
        for name, value in fields.items():
            setattr(self, name, value)
        updated = {key: record | {"revision": self.records.get(key, {}).get("revision", 0) + 1}
                   for key, record in snapshot["apps"].items()}
        try:
            await self._write(updated)
        except OSError:
            for name, value in previous.items():
                setattr(self, name, value)
            raise
        self._sent = published_payloads
        self._showing_warning = None

    async def async_save_icon(self, raw):
        try:
            icon = normalize_bitmap(raw)
        except ValueError as err:
            raise InvalidLayout(str(err)) from err
        async with self._lock:
            self._ensure_active()
            if len(self.icons) >= MAX_LIBRARY_ICONS:
                raise InvalidLayout("Die Bibliothek enthält bereits 100 eigene Icons. Entferne eines, um ein weiteres zu speichern.")
            key = f"icon-{uuid4().hex[:24]}"
            await self._replace_icons(self.icons | {key: icon})
        return {"key": key, "bitmap": icon}

    async def async_delete_icon(self, key):
        async with self._lock:
            self._ensure_active()
            if key not in self.icons:
                raise InvalidLayout("Dieses eigene Icon ist nicht mehr vorhanden.")
            await self._replace_icons({name: icon for name, icon in self.icons.items() if name != key})

    async def _replace_icons(self, icons):
        previous = self.icons
        self.icons = icons
        try:
            await self._write(self.records)
        except OSError:
            self.icons = previous
            raise

    async def async_delete_template(self, key):
        async with self._lock:
            self._ensure_active()
            if key not in self.templates:
                raise InvalidLayout("Wähle eine gespeicherte eigene Vorlage aus.")
            await self._replace_templates({name: item for name, item in self.templates.items() if name != key})
        return self.get_state()

    async def _replace_templates(self, templates):
        previous = self.templates
        self.templates = templates
        try:
            await self._write(self.records)
        except OSError:
            self.templates = previous
            raise

    async def async_set_app_duration(self, key, revision, duration) -> dict:
        """Apply one timing edit using exactly the currently published layout."""
        if type(duration) is not int or not 0 <= duration <= 3600:
            raise InvalidRotation("Gib eine ganze Dauer von 0 bis 3600 Sekunden ein.")
        async with self._lock:
            self._ensure_active()
            record = self._assert_revision(key, revision)
            previous = record["published"]
            if not previous or record.get("operation"):
                raise InvalidRotation("Die Dauer ist hier nur für veröffentlichte Apps ohne offene Übertragung einstellbar.")
            if previous["duration"] == duration:
                return self.get_state()
            await self._read_clock()
            published = previous | {"duration": duration}
            draft = record["draft"]
            if draft["duration"] == previous["duration"]:
                draft = draft | {"duration": duration}
            payload = await self.async_layout_payload(self._app_page(published))
            pending = record | {"operation": "publish", "pending_layout": published, "draft": draft}
            await self._stage_publish(key, record, pending, payload)
            return self.get_state()

    def _assert_revision(self, key, revision) -> dict:
        record = self.records.get(key)
        if record is None or record["revision"] != revision:
            raise RevisionConflict("Der Entwurf wurde andernorts geändert. Lade die App-Liste neu.")
        return record

    async def async_publish(self, key, revision) -> dict:
        async with self._lock:
            self._ensure_active()
            record = self._assert_revision(key, revision)
            if record.get("operation") == "delete":
                raise RevisionConflict("Schliesse zuerst die offene Löschung ab.")
            await self._read_clock()
            pending = record | {"operation": "publish", "pending_layout": deepcopy(record["draft"])}
            published = pending["pending_layout"]
            if any(not page["regions"] for page in published.get("pages", [])):
                raise InvalidLayout("Füge jeder App-Seite vor der Veröffentlichung ein Element hinzu.")
            payload = await self.async_layout_payload(self._app_page(published))
            record = await self._stage_publish(key, record, pending, payload)
            self.error = None
            try:
                await self._read_inventory()
            except AwtrixError as err:
                self._record_error(err)
            return {"key": key, "record": record}

    async def _stage_publish(self, key, previous, pending, payload):
        await self._read_inventory()
        if self._pushed_app_present(key) and not (previous["published"] or previous.get("operation")):
            raise AwtrixError("app_collision", "Diese App-ID ist bereits durch eine andere App auf der Uhr belegt.")
        await self._write(self.records | {key: pending})
        try:
            return await self._finish_publish(key, pending, payload)
        except AwtrixError as err:
            if err.status in (400, 401, 403, 404, 405, 415, 422) and not previous.get("operation"):
                await self._write(self.records | {key: previous})
            raise

    async def _finish_publish(self, key, pending, payload=None):
        published = pending.get("pending_layout", pending["draft"])
        if payload is None:
            payload = await self.async_layout_payload(self._app_page(published))
        await self._put_pushed_app(key, payload)
        record = {"draft": pending["draft"], "published": published, "revision": pending["revision"] + 1}
        await self._write(self.records | {key: record})
        self._sent[key] = payload
        self._watch_entities()
        return record

    async def async_delete(self, key, revision, *, draft_only=False) -> None:
        async with self._lock:
            self._ensure_active()
            record = self._assert_revision(key, revision)
            if record["published"] or record.get("operation"):
                if draft_only:
                    raise RevisionConflict("Die App wurde veröffentlicht oder wird übertragen. Lade die App-Liste neu.")
                await self._read_clock()
                await self._read_inventory()
                self._pushed_app_present(key)
                await self._write(self.records | {key: record | {"operation": "delete"}})
                await self._finish_delete(key)
            else:
                await self._write({k: value for k, value in self.records.items() if k != key})

    async def _finish_delete(self, key):
        await self._remove_pushed_app(key)
        previous = (self.plan, self.plan_revision, self._applied, self._schedule_visibility)
        plan_rules = [rule for rule in self.plan["rules"] if rule.get("app") != key]
        visibility_rules = [rule for rule in self.plan.get("visibility_rules", []) if rule["app"] != key]
        if plan_rules != self.plan["rules"] or visibility_rules != self.plan.get("visibility_rules", []):
            self.plan = self.plan | {"rules": plan_rules, "visibility_rules": visibility_rules}
            self.plan_revision += 1
        self._applied = {channel: value for channel, value in self._applied.items() if channel != f"app/{key}"}
        self._schedule_visibility = {name: value for name, value in self._schedule_visibility.items() if name != key}
        try:
            await self._write({k: value for k, value in self.records.items() if k != key})
        except OSError:
            self.plan, self.plan_revision, self._applied, self._schedule_visibility = previous
            raise
        self._sent.pop(key, None)
        self._watch_entities()

    async def async_test(self, document, *, wake=True) -> None:
        document = normalize_document(document)
        async with self._lock:
            self._ensure_active()
            if monotonic() < self._test_allowed_after:
                raise AwtrixError("busy", "Warte kurz, bis der letzte Uhrtest beendet ist.")
            await self._read_clock()
            if not wake and self.device.get("matrixPower") is False:
                raise InvalidLayout("Das Display ist aus. Schalte es ein oder erlaube der Benachrichtigung, es aufzuwecken.")
            payload = await self.async_layout_payload(document, test=True) | {"wakeup": wake}
            replace_warning = self._showing_warning is not None and monotonic() < self._warning_until
            if replace_warning:
                payload["stack"] = False
            await self.client.request("POST", "notifications", payload)
            self._test_allowed_after = monotonic() + TEST_SECONDS
            if replace_warning:
                self._showing_warning, self._warning_until = None, 0
            self.error = None

    async def async_screen(self) -> dict:
        self._ensure_active(allow_backup=True)
        previous = self._current_app(self._broker_connected())
        was_previewable = self._can_capture_app()
        frame = await self.client.request("GET", "display/screen")
        self._ensure_active(allow_backup=True)
        pixels = frame.get("pixels") if isinstance(frame, dict) else None
        if (not isinstance(pixels, list) or (frame.get("width"), frame.get("height")) != (WIDTH, HEIGHT)
                or len(pixels) != WIDTH * HEIGHT or any(type(pixel) is not int or not 0 <= pixel <= 0xFFFFFF for pixel in pixels)):
            raise AwtrixError("protocol", "Die Uhr hat kein gültiges Bildschirmbild gesendet.")
        active = self._current_app(self._broker_connected())
        transitioning = previous != active
        return frame | {"active": active, "transitioning": transitioning,
                        "app_preview": bool(active and not transitioning and was_previewable and self._can_capture_app())}

    def _can_capture_app(self):
        return (not self._showing_warning and monotonic() >= self._test_allowed_after
                and (not self._timer_app or self._timer_app not in (
                    self.device.get("currentApp"), self._current_app(self._broker_connected()),
                ))
                and self.device.get("matrixPower") is not False)
