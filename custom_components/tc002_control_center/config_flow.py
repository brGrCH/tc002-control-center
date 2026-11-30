"""Discover and validate a single, locally accessible TC002."""

import asyncio
import json

import voluptuous as vol

from homeassistant.components import mqtt
from homeassistant.config_entries import SOURCE_USER, ConfigFlow
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .client import AwtrixClient, AwtrixError, PREFIX, UID, clean_host
from .const import DOMAIN, FIRMWARE_HELP, MIN_FIRMWARE, NAME

DEVICE_TOPIC_SUFFIX = "/state/device"
# Match the MQTT discovery filters declared in manifest.json.
DISCOVERY_TOPICS = ("+/state/device", "+/+/state/device", "+/+/+/state/device")
DISCOVERY_TIMEOUT = 2


def _read_announcement(payload):
    try:
        device = json.loads(payload)
    except (TypeError, ValueError):
        return None
    if (isinstance(device, dict) and device.get("boardType") == "tc002"
            and isinstance(device.get("uid"), str) and UID.fullmatch(device["uid"])):
        return device
    return None


class TC002ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configure one clock per Home Assistant instance."""

    VERSION = 1

    async def async_step_mqtt(self, discovery_info):
        """Prefill identity and network fields from the device announcement."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if (device := _read_announcement(discovery_info.payload)) is None:
            return self.async_abort(reason="not_tc002")
        await self.async_set_unique_id(device["uid"])
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": device.get("hostname") or NAME}
        self._discovered_uid = device["uid"]
        self._suggested = {"host": device.get("ipAddress", ""),
                           "prefix": discovery_info.topic.removesuffix(DEVICE_TOPIC_SUFFIX)}
        return await self._connection_form("user", None)

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is None and self.source == SOURCE_USER:
            self._suggested = await self._discover_connection()
            if self._async_current_entries():
                return self.async_abort(reason="single_instance_allowed")
        return await self._connection_form("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        """Update the address, MQTT prefix or credentials for this clock."""
        return await self._connection_form("reconfigure", user_input, self._get_reconfigure_entry())

    async def _connection_form(self, step, user_input, entry=None):
        errors = {}
        placeholders = {}
        if user_input is not None:
            try:
                host = clean_host(user_input["host"])
            except ValueError:
                errors["host"] = "invalid_host"
            prefix = user_input["prefix"].strip().strip("/")
            if len(prefix) > 240 or not PREFIX.fullmatch(prefix):
                errors["prefix"] = "invalid_prefix"
            if not errors:
                username = user_input.get("username", "")
                password = user_input.get("password", "")
                if not password and entry and username and username == entry.data.get("username"):
                    password = entry.data.get("password", "")
                try:
                    client = AwtrixClient(async_get_clientsession(self.hass), host, username, password)
                    device = await client.verify()
                except AwtrixError as err:
                    errors["base"] = err.code
                    if err.code == "firmware":
                        placeholders = {"installed": str(err), "minimum": ".".join(map(str, MIN_FIRMWARE)),
                                        "url": FIRMWARE_HELP}
                except ValueError:
                    errors["base"] = "auth"
                else:
                    expected = entry.data.get("uid") if entry else getattr(self, "_discovered_uid", device["uid"])
                    discovered_prefix = self._suggested["prefix"] if hasattr(self, "_discovered_uid") else None
                    if expected != device["uid"]:
                        errors["base"] = "wrong_device"
                    elif prefix != discovered_prefix:
                        mqtt_error = await self._check_mqtt(prefix, device["uid"])
                        if mqtt_error == "mqtt_mismatch" or (mqtt_error and not user_input.get("mqtt_skip")):
                            errors["base"] = mqtt_error
                    if not errors:
                        data = {"host": host, "prefix": prefix, "uid": device["uid"], "username": username, "password": password}
                        if entry:
                            return self.async_update_reload_and_abort(entry, data_updates=data)
                        # A pending MQTT discovery should not block a verified manual setup.
                        await self.async_set_unique_id(device["uid"], raise_on_progress=self.source != SOURCE_USER)
                        self._abort_if_unique_id_configured()
                        if self._async_current_entries():
                            return self.async_abort(reason="single_instance_allowed")
                        return self.async_create_entry(title=NAME, data=data)
        fields = vol.Schema({vol.Required("host"): str, vol.Required("prefix"): str,
                             vol.Optional("username"): str,
                             vol.Optional("password"): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                             vol.Optional("mqtt_skip", default=False): bool})
        values = dict(user_input or (entry.data if entry else getattr(self, "_suggested", {})))
        values.pop("password", None)
        return self.async_show_form(step_id=step, data_schema=self.add_suggested_values_to_schema(fields, values),
                                    errors=errors, description_placeholders=placeholders)

    async def _discover_connection(self):
        """Listen for the clock when the integration was installed after MQTT started."""
        candidates = set()

        @callback
        def receive(message):
            if (device := _read_announcement(message.payload)) is None:
                return
            prefix = message.topic.removesuffix(DEVICE_TOPIC_SUFFIX)
            if len(prefix) > 240 or not PREFIX.fullmatch(prefix):
                return
            address = device.get("ipAddress")
            if not isinstance(address, str):
                return
            try:
                host = clean_host(address)
            except ValueError:
                return
            candidates.add((device["uid"], host, prefix))

        subscriptions = []
        try:
            if not mqtt.is_connected(self.hass):
                return {}
            async with asyncio.timeout(DISCOVERY_TIMEOUT):
                for topic in DISCOVERY_TOPICS:
                    subscriptions.append(await mqtt.async_subscribe(self.hass, topic, receive))
                # Give all filters time to receive their announcements before choosing.
                await asyncio.Event().wait()
        except TimeoutError:
            pass
        except (KeyError, HomeAssistantError):
            return {}
        finally:
            for unsubscribe in subscriptions:
                unsubscribe()

        if len(candidates) == 1:
            _, host, prefix = candidates.pop()
            return {"host": host, "prefix": prefix}
        return {}

    async def _check_mqtt(self, prefix, uid):
        try:
            if not mqtt.is_connected(self.hass):
                return "mqtt_unverified"
        except KeyError:
            return "mqtt_unverified"
        observed = asyncio.get_running_loop().create_future()

        @callback
        def receive(message):
            if observed.done():
                return
            try:
                device = json.loads(message.payload)
            except (TypeError, ValueError):
                return
            if isinstance(device, dict) and UID.fullmatch(str(device.get("uid", ""))):
                observed.set_result(device["uid"] == uid)

        unsubscribe = None
        try:
            async with asyncio.timeout(4):
                unsubscribe = await mqtt.async_subscribe(self.hass, f"{prefix}{DEVICE_TOPIC_SUFFIX}", receive)
                return None if await observed else "mqtt_mismatch"
        except (TimeoutError, KeyError, HomeAssistantError):
            return "mqtt_unverified"
        finally:
            if unsubscribe:
                unsubscribe()
