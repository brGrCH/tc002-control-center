"""Register the clock actions used by Home Assistant automations."""

import probatio

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.service import async_register_admin_service

from .client import AwtrixError
from .const import DOMAIN
from .localization import localize
from .model import InvalidLayout
from .rotation import InvalidRotation
from .runtime import RevisionConflict


def _text(maximum):
    return probatio.All(str, str.strip, probatio.Length(min=1, max=maximum))


def _duration(value):
    if type(value) not in (int, float) or not 1 <= value <= 120 or int(value) != value:
        raise probatio.Invalid("Die Dauer muss eine ganze Zahl zwischen 1 und 120 Sekunden sein.")
    return int(value)


def _whole(value):
    if type(value) not in (int, float) or not 1 <= value <= 65535 or int(value) != value:
        raise probatio.Invalid("Use a whole number from 1 to 65535.")
    return int(value)


SCHEMAS = {
    "show_app": probatio.Schema({
        probatio.Required("app"): _text(80),
        probatio.Optional("mode", default="temporary"): probatio.In(("temporary", "fixed")),
    }),
    "resume_rotation": probatio.Schema({}),
    "acknowledge_notification": probatio.Schema({probatio.Required("notification"): _text(80)}),
    "send_message": probatio.Schema({
        probatio.Required("message"): _text(240),
        probatio.Optional("duration", default=5): _duration,
        probatio.Optional("wake_display", default=False): bool,
    }),
    "set_indicator": probatio.Schema({
        probatio.Required("indicator"): _whole,
        probatio.Optional("power", default=True): bool,
        probatio.Optional("color"): _text(7),
        probatio.Optional("effect", default="steady"): probatio.In(("steady", "blink", "fade")),
        probatio.Optional("period", default=500): _whole,
    }),
}


def get_runtime(hass):
    return next((entry.runtime_data for entry in hass.config_entries.async_entries(DOMAIN)
                 if getattr(entry, "runtime_data", None) is not None), None)


@callback
def async_setup_services(hass) -> None:
    """Register once, including when the clock entry is not loaded."""
    async def handle(call):
        language = getattr(hass.config, "language", "")
        runtime = get_runtime(hass)
        if runtime is None:
            raise ServiceValidationError(localize("Die Kontrollzentrale ist noch nicht eingerichtet oder die Uhr ist nicht geladen.", language))
        data = call.data
        try:
            match call.service:
                case "show_app":
                    await runtime.async_show_app(data["app"], fix=data["mode"] == "fixed")
                case "resume_rotation":
                    await runtime.async_resume_rotation()
                case "acknowledge_notification":
                    await runtime.async_ack_warning(data["notification"], allow_inactive=True)
                case "send_message":
                    await runtime.async_send_message(data["message"], data["duration"], data["wake_display"])
                case "set_indicator":
                    await runtime.async_edit_indicator(data)
        except (InvalidLayout, InvalidRotation, RevisionConflict) as err:
            raise ServiceValidationError(localize(str(err), language)) from err
        except AwtrixError as err:
            runtime.diagnostics.command_error(call.service, err)
            raise HomeAssistantError(localize(str(err), language)) from err
        except OSError as err:
            raise HomeAssistantError(localize("Home Assistant konnte den Stand der Kontrollzentrale nicht speichern.", language)) from err

    for service, schema in SCHEMAS.items():
        async_register_admin_service(hass, DOMAIN, service, handle, schema)
