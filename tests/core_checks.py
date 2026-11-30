"""Exercise integration entry points against Home Assistant Core in isolation."""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.auth.models import User
from homeassistant.auth.permissions.models import PermissionLookup
from homeassistant.components import logbook, mqtt, websocket_api
from homeassistant.components.logbook.models import LogbookConfig, async_event_to_row
from homeassistant.components.logbook.processor import EventProcessor
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.const import __version__ as CORE_VERSION
from homeassistant.core import HomeAssistant, SupportsResponse, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry, entity_registry, issue_registry
from homeassistant.helpers.discovery_flow import DiscoveryKey
from homeassistant.helpers.service_info.mqtt import MqttServiceInfo
from homeassistant.util import dt as dt_util

from custom_components import tc002_control_center as integration
from custom_components.tc002_control_center import config_flow, logbook as clock_logbook
from custom_components.tc002_control_center.app_data import AppData
from custom_components.tc002_control_center.client import AwtrixClient
from custom_components.tc002_control_center.config_flow import TC002ConfigFlow
from custom_components.tc002_control_center.const import DOMAIN, EVENT_INPUT_ACTION
from custom_components.tc002_control_center.runtime import ClockRuntime

BASELINE = "2026.11.2"
UID = "0123456789ab"
OTHER_UID = "9876543210ab"
HOST = "192.0.2.42"
PREFIX = "qa/clock"
TOPIC = f"{PREFIX}/state/device"


class DemoClock:
    """Model the responses and writes used by setup and backup."""

    def __init__(self):
        self.uid = UID
        self.settings = {"autoTransition": True, "brightness": 148, "blockNavigation": False}
        self.requests = []

    async def request(self, method, path, payload=None):
        self.requests.append((method, path, payload))
        if (method, path) == ("GET", "device"):
            return {"uid": self.uid, "boardType": "tc002", "version": "1.2.3", "matrixPower": True}
        if (method, path) == ("GET", "capabilities"):
            return {"display": {"width": 52, "height": 16}, "layouts": True}
        if (method, path) == ("GET", "settings"):
            return self.settings.copy()
        if (method, path) == ("GET", "apps"):
            return []
        if (method, path) == ("PATCH", "settings"):
            self.settings.update(payload)
            return self.settings.copy()
        raise AssertionError(f"Unexpected simulated device request {method} {path}")


@asynccontextmanager
async def isolated_core(clock):
    """Run the actual Core flow manager without starting unrelated components."""
    async def request(_client, method, path, payload=None):
        return await clock.request(method, path, payload)

    with TemporaryDirectory(prefix="tc002-core-check-") as config_dir:
        hass = HomeAssistant(config_dir)
        device_registry.async_setup(hass)
        hass.config_entries = config_entries.ConfigEntries(hass, {})
        await issue_registry.async_load(hass)
        await hass.config_entries.async_initialize()
        try:
            with (
                patch.object(config_entries, "_async_get_flow_handler", return_value=TC002ConfigFlow),
                patch.object(hass.config_entries, "async_setup", return_value=True),
                patch.object(config_flow, "async_get_clientsession", return_value=None),
                patch.object(AwtrixClient, "request", new=request),
            ):
                yield hass
        finally:
            await hass.async_stop(force=True)


def suggested_values(result):
    return {field.schema: field.description["suggested_value"] for field in result["data_schema"].schema
            if isinstance(field.description, dict) and "suggested_value" in field.description}


async def confirm_discovered_clock(hass, clock):
    """Accept a retained MQTT identity only after it matches the HTTP device."""
    announcement = MqttServiceInfo(
        topic=TOPIC, payload=json.dumps({"uid": UID, "boardType": "tc002", "hostname": "Test clock", "ipAddress": HOST}),
        qos=0, retain=True, subscribed_topic="+/+/state/device", timestamp=monotonic(),
    )
    flows = hass.config_entries.flow
    discovery_key = DiscoveryKey(domain="mqtt", key=TOPIC, version=1)
    context = {"source": config_entries.SOURCE_MQTT, "discovery_key": discovery_key}
    preview = await flows.async_init(DOMAIN, context=context, data=announcement)
    assert preview["type"] is FlowResultType.FORM and preview["step_id"] == "user"
    assert suggested_values(preview) == {"host": HOST, "prefix": PREFIX}
    assert not hass.config_entries.async_entries(DOMAIN) and not clock.requests

    values = {"host": HOST, "prefix": PREFIX}
    flow_id = preview["flow_id"]
    clock.uid = OTHER_UID
    rejected = await flows.async_configure(flow_id, values)
    assert rejected["type"] is FlowResultType.FORM and rejected["errors"] == {"base": "wrong_device"}
    assert not hass.config_entries.async_entries(DOMAIN)

    clock.uid = UID
    created = await flows.async_configure(flow_id, values)
    assert created["type"] is FlowResultType.CREATE_ENTRY
    entry = created["result"]
    assert entry.source == config_entries.SOURCE_MQTT and entry.unique_id == UID
    assert entry.data == {"host": HOST, "prefix": PREFIX, "uid": UID, "username": "", "password": ""}
    assert hass.config_entries.async_entries(DOMAIN) == [entry]
    return entry


async def core_manual_setup():
    @callback
    def unsubscribe():
        pass

    async def subscribe(_hass, topic, receive):
        if topic == TOPIC:
            receive(SimpleNamespace(payload=json.dumps({"uid": OTHER_UID})))
        else:
            assert topic in config_flow.DISCOVERY_TOPICS
        return unsubscribe

    async with isolated_core(DemoClock()) as hass:
        with (
            patch.object(mqtt, "is_connected", return_value=True) as connected,
            patch.object(mqtt, "async_subscribe", side_effect=subscribe),
            patch.object(config_flow, "DISCOVERY_TIMEOUT", 0.01),
        ):
            flows = hass.config_entries.flow
            preview = await flows.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
            assert preview["type"] is FlowResultType.FORM and not suggested_values(preview)
            flow_id = preview["flow_id"]
            values = {"host": HOST, "prefix": PREFIX}
            rejected = await flows.async_configure(flow_id, values | {"mqtt_skip": True})
            assert rejected["type"] is FlowResultType.FORM and rejected["errors"] == {"base": "mqtt_mismatch"}
            connected.return_value = False
            unverified = await flows.async_configure(flow_id, values)
            assert unverified["type"] is FlowResultType.FORM and unverified["errors"] == {"base": "mqtt_unverified"}
            assert not hass.config_entries.async_entries(DOMAIN)
            created = await flows.async_configure(flow_id, values | {"mqtt_skip": True})
            assert created["type"] is FlowResultType.CREATE_ENTRY
            assert created["result"].source == config_entries.SOURCE_USER and created["result"].unique_id == UID
            assert created["result"].data["prefix"] == PREFIX
    print("PASS Core manual setup, MQTT mismatch rejection and explicit unverified fallback")


async def core_setup_after_install():
    """Open the user flow before Core has subscribed to the integration's manifest."""
    announcement = {"uid": UID, "boardType": "tc002", "ipAddress": HOST}
    second_announcement = {"uid": OTHER_UID, "boardType": "tc002", "ipAddress": "192.0.2.43"}
    include_second_clock = True
    active_subscriptions = set()

    async def subscribe(_hass, topic, receive):
        active_subscriptions.add(topic)

        def send(actual_topic, payload):
            receive(SimpleNamespace(topic=actual_topic, payload=json.dumps(payload)))

        if topic == "+/+/state/device":
            send("qa/incomplete/state/device", {"uid": OTHER_UID, "boardType": "tc002"})
            send(TOPIC, announcement)
            send(TOPIC, announcement)
        if include_second_clock and topic == "+/state/device":
            send("other/state/device", second_announcement)
        if topic == TOPIC:
            send(TOPIC, announcement)
        return lambda: active_subscriptions.remove(topic)

    clock = DemoClock()
    async with isolated_core(clock) as hass:
        flows = hass.config_entries.flow
        with (
            patch.object(mqtt, "is_connected", return_value=True),
            patch.object(mqtt, "async_subscribe", side_effect=subscribe),
            patch.object(config_flow, "DISCOVERY_TIMEOUT", 0.01),
        ):
            ambiguous = await flows.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
            assert not suggested_values(ambiguous) and not active_subscriptions
            flows.async_abort(ambiguous["flow_id"])

            include_second_clock = False
            preview = await flows.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
            assert suggested_values(preview) == {"host": HOST, "prefix": PREFIX}
            assert not active_subscriptions and not clock.requests

            mqtt_info = MqttServiceInfo(topic=TOPIC, payload=json.dumps(announcement), qos=0, retain=True,
                                       subscribed_topic="+/+/state/device", timestamp=monotonic())
            context = {"source": config_entries.SOURCE_MQTT,
                       "discovery_key": DiscoveryKey(domain="mqtt", key=TOPIC, version=1)}
            discovered = await flows.async_init(DOMAIN, context=context, data=mqtt_info)
            assert discovered["type"] is FlowResultType.FORM

            created = await flows.async_configure(preview["flow_id"], suggested_values(preview))
            assert created["type"] is FlowResultType.CREATE_ENTRY
            assert created["result"].unique_id == UID and not active_subscriptions
            assert hass.config_entries.async_entries(DOMAIN) == [created["result"]]
    print("PASS Core setup after Marketplace install: MQTT prefill, multiple-clock fallback and concurrent discovery")


async def core_input_logbook():
    """Resolve a real service state change back to the clock in Home Assistant's logbook."""
    clock = DemoClock()
    async with isolated_core(clock) as hass:
        entry = await confirm_discovered_clock(hass, clock)
        runtime = ClockRuntime(hass, entry, clock)
        hass.data[logbook.DOMAIN] = LogbookConfig({})
        logbook._process_logbook_platform(hass, DOMAIN, clock_logbook)
        entity = "light.desk"

        async def set_light(call):
            hass.states.async_set(entity, "on" if call.service == "toggle" else "off", context=call.context)

        hass.services.async_register("light", "toggle", set_light)
        hass.services.async_register("light", "turn_on", set_light)
        hass.states.async_set(entity, "off")
        events = []

        @callback
        def record(event):
            events.append(event)

        hass.bus.async_listen(EVENT_INPUT_ACTION, record)
        hass.bus.async_listen(EVENT_STATE_CHANGED, record)
        await runtime._execute_input({"action": "toggle_entity", "target": entity}, 1)
        await runtime._execute_input({"action": "dim_light", "target": entity}, 2)
        await hass.async_block_till_done()

        first_origin, first_change, second_origin, second_change = events
        assert first_origin.context is first_change.context and second_origin.context is second_change.context
        assert first_origin.context.id != second_origin.context.id
        processor = EventProcessor(hass, (EVENT_INPUT_ACTION,))
        activity = processor.humanify([async_event_to_row(event) for event in events])
        changes = [line for line in activity if line.get("entity_id") == entity]
        assert [line["context_name"] for line in changes] == ["Ulanzi TC002", "Ulanzi TC002"]
    print("PASS Core logbook identifies the Ulanzi TC002 as the source of button and dial actions")


class Connection:
    """Send commands through Core's real authenticated-connection dispatcher."""

    def __init__(self, hass, user):
        self.messages = asyncio.Queue()
        self.connection = websocket_api.ActiveConnection(
            logging.getLogger("tc002-core-check.websocket"), hass, self.messages.put_nowait, user, None, None,
        )
        self.message_id = 0

    async def send(self, action, **fields):
        self.message_id += 1
        self.connection.async_handle({"id": self.message_id, "type": f"{DOMAIN}/command", "action": action, **fields})
        raw = await asyncio.wait_for(self.messages.get(), timeout=10)
        result = raw if isinstance(raw, dict) else json.loads(raw)
        assert result["id"] == self.message_id and result["type"] == "result", result
        return result

    async def run(self, action, **fields):
        response = await self.send(action, **fields)
        assert response["success"], response
        return response["result"]


async def core_websocket_and_backup():
    clock = DemoClock()
    async with isolated_core(clock) as hass:
        entry = await confirm_discovered_clock(hass, clock)
        print("PASS Core MQTT discovery preview, mismatched identity rejection and confirmed setup")

        runtime = entry.runtime_data = ClockRuntime(hass, entry, clock)
        websocket_api.async_register_command(hass, integration.async_handle_command)
        permissions = PermissionLookup(entity_registry.async_get(hass), device_registry.async_get(hass))
        owner = User(name="QA owner", perm_lookup=permissions, is_active=True, is_owner=True)
        member = User(name="QA member", perm_lookup=permissions, is_active=True)
        assert not member.is_admin and owner.is_admin
        member_connection = Connection(hass, member)
        owner_connection = Connection(hass, owner)
        entity_id = "sensor.qa_co2"
        hass.states.async_set(entity_id, "840", {"unit_of_measurement": "ppm", "device_class": "carbon_dioxide"})
        draft = {"name": "QA air quality", "regions": [
            {"id": "value", "type": "text", "entity": entity_id, "box": [0, 0, 52, 16]},
        ]}
        try:
            requests_before = clock.requests.copy()
            for action, fields in (("state", {}), ("save", {"document": draft}), ("backup_export", {})):
                denied = await member_connection.send(action, **fields)
                assert not denied["success"] and denied["error"]["code"] == websocket_api.ERR_UNAUTHORIZED, denied
            assert not runtime.records and clock.requests == requests_before
            assert not Path(runtime.store.path).exists()
            print("PASS real Core WebSocket admin gate for read, write and backup commands")

            saved = await owner_connection.run("save", document=draft)
            key = saved["key"]
            expected_draft = saved["record"]["draft"]
            first_store = ClockRuntime(hass, entry, clock).store
            assert (await first_store.async_load())["apps"][key]["draft"] == expected_draft
            before_local_export = clock.requests.copy()
            local = await owner_connection.run("backup_export", include_entities=True, backup_include_native=False)
            assert local["config"]["native"] is None and clock.requests == before_local_export
            local_preview = await owner_connection.run("backup_preview", shared=local)
            assert local_preview["scope"] == "configuration" and local_preview["counts"]["apps"] == 1
            backup = await owner_connection.run("backup_export", include_entities=True)
            inspection = await owner_connection.run("backup_preview", shared=backup)
            assert inspection["scope"] == "complete" and inspection["counts"]["apps"] == 1
            reference, = inspection["references"]
            assert reference["suggestion"] == entity_id
            await owner_connection.run("save", document=draft | {"name": "Changed"}, key=key, revision=1)
            clock.settings["brightness"] = 39

            await owner_connection.run("backup_restore", shared=backup, restore_choices={reference["key"]: entity_id})
            assert clock.settings["brightness"] == 148
            restarted = ClockRuntime(hass, entry, clock)
            assert (await restarted.store.async_load())["apps"][key]["draft"] == expected_draft
            await restarted.backup.async_start()
            assert restarted.backup.state() == {"pending": False, "previous": True, "started": None}
            print("PASS Core Store save, backup preview, restore and reload of committed settings")
        finally:
            owner_connection.connection.async_handle_close()
            member_connection.connection.async_handle_close()
            await runtime.async_stop()


async def core_app_data():
    """Exercise structured inputs through the Core response service registry."""
    service_calls = []
    now = dt_util.as_local(datetime.now(timezone.utc))
    async with isolated_core(None) as hass:
        hass.states.async_set("weather.demo", "rainy", {"temperature_unit": "°C"})
        hass.states.async_set("calendar.collection", "off")

        async def weather(call):
            service_calls.append(call.service)
            assert call.data == {"entity_id": "weather.demo", "type": "hourly"}
            return {"weather.demo": {"forecast": [{
                "datetime": (now + timedelta(hours=1)).isoformat(),
                "temperature": 9, "precipitation_probability": 75,
            }]}}

        async def calendar(call):
            service_calls.append(call.service)
            assert call.data == {"entity_id": "calendar.collection", "duration": {"days": 60}}
            return {"calendar.collection": {"events": [{
                "summary": "Paper", "start": (now.date() + timedelta(days=2)).isoformat(),
            }]}}

        hass.services.async_register("weather", "get_forecasts", weather, supports_response=SupportsResponse.ONLY)
        hass.services.async_register("calendar", "get_events", calendar, supports_response=SupportsResponse.ONLY)
        readings = AppData(hass)
        requested = {("weather.demo", "tc002_forecast_temperature_0"), ("weather.demo", "tc002_forecast_rain_0"),
                     ("calendar.collection", "tc002_calendar_summary"), ("calendar.collection", "tc002_calendar_remaining")}
        result = await readings.async_values(requested)
        assert result == {
            ("weather.demo", "tc002_forecast_temperature_0"): ("9", "°C"),
            ("weather.demo", "tc002_forecast_rain_0"): ("75", "%"),
            ("calendar.collection", "tc002_calendar_summary"): ("Paper", ""),
            ("calendar.collection", "tc002_calendar_remaining"): ("2", "d"),
        }
        assert await readings.async_values(requested) == result and len(service_calls) == 2
    print("PASS Core response services for hourly weather and next calendar collection")


if __name__ == "__main__":
    assert CORE_VERSION == BASELINE, f"Expected Home Assistant Core {BASELINE}, got {CORE_VERSION}"
    asyncio.run(core_manual_setup())
    asyncio.run(core_setup_after_install())
    asyncio.run(core_input_logbook())
    asyncio.run(core_websocket_and_backup())
    asyncio.run(core_app_data())
