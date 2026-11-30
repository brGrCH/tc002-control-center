"""Home Assistant entry point for TC002 Control Center."""

import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.components import frontend, mqtt, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import config_validation as cv
from homeassistant.loader import async_get_loaded_integration

from .client import AwtrixClient, AwtrixError
from .const import DOMAIN, NAME, NAVIGATION_OWNED, PANEL_PATH
from .localization import localize, localize_panel_result
from .model import InvalidLayout
from .native_import import prepare_native
from .rotation import InvalidRotation
from .schedule import InvalidSchedule
from .runtime import ClockRuntime, RevisionConflict
from .services import async_setup_services, get_runtime
from .templates import BUILTIN_TEMPLATES

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_LOGGER = logging.getLogger(__name__)
PLATFORMS = ("sensor", "binary_sensor", "switch")


def _asset_path(hass) -> str:
    version = async_get_loaded_integration(hass, DOMAIN).version
    return f"/{PANEL_PATH}-assets/{version}"


def _clock_client(hass, entry) -> AwtrixClient:
    return AwtrixClient(async_get_clientsession(hass), entry.data["host"],
                        entry.data.get("username", ""), entry.data.get("password", ""))


async def async_setup(hass, _config) -> bool:
    """Register versioned local assets and authenticated commands once."""
    await hass.http.async_register_static_paths([
        StaticPathConfig(_asset_path(hass), str(Path(__file__).parent / "frontend"), True),
    ])
    websocket_api.async_register_command(hass, async_handle_command)
    async_setup_services(hass)
    return True


async def async_setup_entry(hass, entry) -> bool:
    """Start the clock runtime and register its sidebar panel."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady(localize("Die MQTT-Integration ist noch nicht verfügbar.", getattr(hass.config, "language", "")))
    runtime = ClockRuntime(hass, entry, _clock_client(hass, entry))
    entry.runtime_data = runtime
    panel_registered = False
    try:
        await runtime.async_start()
        await panel_custom.async_register_panel(
            hass, frontend_url_path=PANEL_PATH, webcomponent_name="tc002-control-center-panel",
            sidebar_title=NAME, sidebar_icon="mdi:dots-grid", module_url=f"{_asset_path(hass)}/panel.js",
            embed_iframe=False, require_admin=True, config_panel_domain=DOMAIN,
        )
        panel_registered = True
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        if panel_registered:
            frontend.async_remove_panel(hass, PANEL_PATH)
        await runtime.async_stop()
        entry.runtime_data = None
        raise
    return True


async def async_unload_entry(hass, entry) -> bool:
    """Remove listeners and sidebar without changing the contents of the clock."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.async_stop()
    frontend.async_remove_panel(hass, PANEL_PATH)
    entry.runtime_data = None
    return True


async def async_remove_entry(hass, entry) -> None:
    """Release a firmware button lock previously acquired by this entry."""
    if not entry.options.get(NAVIGATION_OWNED):
        return
    client = _clock_client(hass, entry)
    try:
        device = await client.request("GET", "device")
        if not entry.data.get("uid") or not isinstance(device, dict) or device.get("uid") != entry.data["uid"]:
            raise AwtrixError("wrong_device", "The configured address belongs to another device")
        settings = await client.request("GET", "settings")
        if not isinstance(settings, dict) or type(settings.get("blockNavigation")) is not bool:
            raise AwtrixError("unsupported", "The firmware did not report the button lock setting")
        if settings["blockNavigation"]:
            await client.request("PATCH", "settings", {"blockNavigation": False})
            settings = await client.request("GET", "settings")
            if not isinstance(settings, dict) or settings.get("blockNavigation") is not False:
                raise AwtrixError("protocol", "The firmware did not confirm that buttons are unlocked")
    except AwtrixError as err:
        _LOGGER.warning(
            "Could not restore firmware button and knob control on the TC002 during removal (%s). "
            "When the clock is reachable, open its AWTRIX web UI and switch off Block buttons under "
            "Display → App rotation, then save.",
            err.code,
        )


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/command",
    vol.Required("action"): vol.In(("state", "screen", "save", "publish", "delete", "delete_draft", "test", "rotation_order",
                                   "rotation_visibility", "rotation_show", "rotation_fix", "rotation_resume", "rotation_timing",
                                   "rotation_duration", "profile", "kitchen_timer", "display_edit", "indicator_edit", "plan_save",
                                   "warning_save", "warning_delete", "warning_ack", "warning_test",
                                   "warning_sounds", "warning_sound_test", "inputs_save", "inputs_navigation", "sync_now",
                                   "layout_prepare", "layout_export", "layout_import", "layout_thumbnails", "native_prepare", "template_save", "template_delete",
                                   "backup_export", "package_export", "backup_preview", "backup_restore", "backup_resume", "backup_rollback", "backup_upload",
                                   "icon_list", "icon_save", "icon_delete", "palette_save", "chart_preview", "app_config_read", "app_config_save")),
    vol.Optional("key"): str,
    vol.Optional("profile_kind"): vol.In(("inputs",)),
    vol.Optional("profile_action"): vol.In(("save", "apply", "delete")),
    vol.Optional("language", default="en"): str,
    vol.Optional("revision", default=0): vol.All(int, vol.Range(min=0)),
    vol.Optional("document"): dict,
    vol.Optional("order", default=list): [str],
    vol.Optional("expected", default=list): [str],
    vol.Optional("enabled"): bool,
    vol.Optional("expected_blocked"): bool,
    vol.Optional("expected_enabled"): bool,
    vol.Optional("bindings", default=dict): dict,
    vol.Optional("duration"): int,
    vol.Optional("timing", default=dict): dict,
    vol.Optional("display", default=dict): dict,
    vol.Optional("indicator_config", default=dict): dict,
    vol.Optional("plan", default=dict): dict,
    vol.Optional("warning", default=dict): dict,
    vol.Optional("sound"): str,
    vol.Optional("speech"): str,
    vol.Optional("shared"): dict,
    vol.Optional("choices", default=list): [str],
    vol.Optional("include_entities", default=False): bool,
    vol.Optional("bitmap"): dict,
    vol.Optional("palette", default=dict): dict,
    vol.Optional("package_selection", default=dict): dict,
    vol.Optional("queries", default=list): [dict],
    vol.Optional("apps_version"): str,
    vol.Optional("app_config", default=dict): dict,
    vol.Optional("app_config_expected", default=dict): dict,
    vol.Optional("restore_choices", default=dict): dict,
    vol.Optional("backup_include_native", default=True): bool,
    vol.Optional("backup_token"): str,
    vol.Optional("backup_part", default=""): str,
    vol.Optional("backup_final", default=False): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def async_handle_command(hass, connection, message) -> None:
    """Dispatch a validated admin request for the configured clock."""
    message_id = message["id"]
    language = message["language"]
    runtime = get_runtime(hass)
    if runtime is None:
        connection.send_error(message_id, "not_ready", localize("Die Integration ist noch nicht eingerichtet.", language))
        return
    action = message["action"]
    key, revision = message.get("key"), message["revision"]
    try:
        match action:
            case "state":
                result = runtime.get_state(message.get("apps_version"))
            case "screen":
                result = await runtime.async_screen()
            case "save":
                result = await runtime.async_save(message.get("document"), key, revision)
            case "publish":
                result = await runtime.async_publish(key, revision)
            case "delete" | "delete_draft":
                await runtime.async_delete(key, revision, draft_only=action == "delete_draft")
                result = {}
            case "test":
                await runtime.async_test(message.get("document"))
                result = {}
            case "palette_save":
                result = await runtime.async_palette(key, message.get("palette"))
            case "chart_preview":
                result = await runtime.async_chart_preview(message["queries"])
            case "app_config_read":
                result = await runtime.async_app_config(key)
            case "app_config_save":
                result = await runtime.async_save_app_config(key, message["app_config"], message["app_config_expected"])
            case "rotation_order":
                result = await runtime.async_reorder(message["expected"], message["order"])
            case "rotation_visibility":
                result = await runtime.async_set_visibility(key, message.get("enabled"), message.get("expected_enabled"))
            case "rotation_show" | "rotation_fix":
                result = await runtime.async_show_app(key, fix=action == "rotation_fix")
            case "rotation_resume":
                result = await runtime.async_resume_rotation()
            case "profile":
                result = await runtime.async_profile(message.get("profile_action"), key or "")
            case "kitchen_timer":
                result = await runtime.async_kitchen_timer(key)
            case "rotation_timing":
                result = await runtime.async_edit_timing(message["timing"])
            case "rotation_duration":
                result = await runtime.async_set_app_duration(key, revision, message.get("duration"))
            case "display_edit":
                result = await runtime.async_edit_display(message["display"])
            case "indicator_edit":
                result = await runtime.async_edit_indicator(message["indicator_config"])
            case "plan_save":
                result = await runtime.async_save_plan(message["plan"], revision)
            case "warning_save":
                result = await runtime.async_save_warning(message["warning"], revision)
            case "warning_delete":
                result = await runtime.async_delete_warning(key, revision)
            case "warning_ack":
                result = await runtime.async_ack_warning(key)
            case "warning_test":
                await runtime.async_test_warning(message["warning"])
                result = {}
            case "warning_sounds":
                result = await runtime.async_list_sounds()
            case "warning_sound_test":
                await runtime.async_test_sound(message.get("sound"), message.get("speech"))
                result = {}
            case "inputs_save":
                result = await runtime.async_save_inputs(message["bindings"], revision)
            case "inputs_navigation":
                result = await runtime.async_set_input_navigation(message.get("enabled"), message.get("expected_blocked"))
            case "sync_now":
                result = await runtime.async_sync_now()
            case "layout_prepare":
                result = runtime.prepare_layout(message.get("shared"), key)
            case "layout_thumbnails":
                result = runtime.layout_thumbnails()
            case "native_prepare":
                result = prepare_native(message.get("shared"), key, hass.states.async_all())
            case "layout_export":
                result = runtime.export_layout(message.get("document"), key, include_entities=message["include_entities"])
            case "layout_import":
                result = await runtime.async_import_layout(message.get("shared"), message["choices"])
            case "template_save":
                result = await runtime.async_save_template(message.get("document"), message.get("shared"), message["choices"])
            case "template_delete":
                result = await runtime.async_delete_template(key)
            case "backup_export":
                result = await runtime.backup.async_export(message["include_entities"],
                                                           include_native=message["backup_include_native"])
            case "package_export":
                result = await runtime.backup.async_export_package(key, message["package_selection"], message["include_entities"])
            case "backup_preview":
                result = await runtime.backup.async_preview(message.get("shared", {}))
            case "backup_upload":
                result = await runtime.backup.async_upload(message.get("backup_token"), connection.user.id,
                                                           message["backup_part"], message["backup_final"])
            case "backup_restore":
                token = message.get("backup_token")
                shared = runtime.backup.uploaded_backup(token, connection.user.id) if token else message.get("shared", {})
                result = await runtime.backup.async_restore(shared, message["restore_choices"])
                if token:
                    runtime.backup.discard_upload(token)
            case "backup_resume":
                result = await runtime.backup.async_resume()
            case "backup_rollback":
                result = await runtime.backup.async_rollback()
            case "icon_list":
                result = runtime.icons
            case "icon_save":
                result = await runtime.async_save_icon(message.get("bitmap"))
            case "icon_delete":
                await runtime.async_delete_icon(key)
                result = {}
    except InvalidLayout as err:
        connection.send_error(message_id, "invalid_layout", localize(str(err), language))
    except RevisionConflict as err:
        connection.send_error(message_id, "conflict", localize(str(err), language))
    except InvalidRotation as err:
        connection.send_error(message_id, "invalid_rotation", localize(str(err), language))
    except InvalidSchedule as err:
        connection.send_error(message_id, "invalid_schedule", localize(str(err), language))
    except AwtrixError as err:
        runtime.diagnostics.command_error(action, err)
        connection.send_error(message_id, err.code, localize(str(err), language))
    except OSError:
        connection.send_error(message_id, "storage", localize("Home Assistant konnte den App-Stand nicht speichern.", language))
    else:
        shipped = BUILTIN_TEMPLATES.keys() - runtime.templates.keys()
        connection.send_result(message_id, localize_panel_result(
            result, action, language, builtin_template=key in shipped, builtin_keys=shipped,
        ))
