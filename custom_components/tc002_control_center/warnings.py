"""Validate and evaluate notifications and their output channels."""

from decimal import Decimal, InvalidOperation
import re

from .model import ENTITY_ID, IDENTIFIER, InvalidLayout, NUMERIC_TEXT, UNIT_FORMAT_FIELDS, normalize_document
from .schedule import InvalidSchedule, normalize_window, within_windows

SLICE_SECONDS = 5
OPERATORS = ("above", "below", "equals")
END_MODES = ("condition", "duration", "ack")
SOUND_NAME = re.compile(r"(?:[A-Za-z0-9_-]{1,32}/)?[A-Za-z0-9_-]{1,32}")
SPEECH = "tc002:speech"
TONE_PRESETS = {
    "preset:chime": ("Signalton", "signal:d=8,o=6,b=160:c,e"),
    "preset:double": ("Doppelton", "double:d=16,o=6,b=140:g,p,g"),
    "preset:alarm": ("Warnton", "alert:d=8,o=5,b=160:a,e6,a,e6"),
}


def normalize_sound(name):
    if not isinstance(name, str) or (name and name != SPEECH and name not in TONE_PRESETS and not SOUND_NAME.fullmatch(name)):
        raise InvalidLayout("Wähle einen gespeicherten Ton der Uhr oder Stumm.")
    return name


def normalize_speech(value):
    if not isinstance(value, str) or not value.strip() or len(value.strip().encode("utf-8", errors="replace")) > 512:
        raise InvalidLayout("Gib einen Ansagetext mit 1 bis 512 UTF-8-Bytes ein.")
    return value.strip()


def sound_payload(name, speech=None):
    if name == SPEECH:
        return {"speech": normalize_speech(speech)}
    preset = TONE_PRESETS.get(name)
    return {"rtttl": preset[1]} if preset else {"file": name}


def _normalize_channel(raw, *, allow_off):
    if not isinstance(raw, dict):
        raise InvalidSchedule("Der Zeitplan der Benachrichtigung ist ungültig.")
    mode = raw.get("mode")
    if mode == "always" or (mode == "off" and allow_off):
        return {"mode": mode, "windows": []}
    windows = raw.get("windows")
    if mode != "scheduled" or not isinstance(windows, list) or not 1 <= len(windows) <= 14:
        raise InvalidSchedule("Füge zwischen einem und 14 Zeitfenstern hinzu.")
    return {"mode": "scheduled", "windows": [normalize_window(window) for window in windows]}


def channel_allowed(warning, channel, now):
    plan = warning.get(channel, {"mode": "always"})
    return plan["mode"] == "always" or (plan["mode"] == "scheduled" and within_windows(plan["windows"], now))


def delivery_status(warning, status, now, power, *, showing=False):
    """Describe the current output gates using the same checks as delivery."""
    if not warning["enabled"]:
        return {"display": "disabled", "sound": "disabled"}
    if warning.get("display_timing", {}).get("mode") == "off":
        display = "off"
    elif not channel_allowed(warning, "display_timing", now):
        display = "outside"
    elif showing:
        display = "showing"
    elif power is False and not warning.get("wake"):
        display = "screen_off"
    else:
        display = "ready"
    if not warning.get("sound"):
        sound = "muted"
    elif status.get("sound_played") == warning["sound"]:
        sound = "played"
    elif not channel_allowed(warning, "sound_timing", now):
        sound = "outside"
    else:
        sound = "ready"
    return {"display": display, "sound": sound}


def _warning_entity(value, *, allow_empty=False):
    if allow_empty and value in (None, ""):
        return ""
    if not isinstance(value, str) or len(value) > 255 or not ENTITY_ID.fullmatch(value):
        raise InvalidLayout("Wähle eine Home-Assistant-Entität für die Benachrichtigung.")
    return value


def warning_layout(raw, *, preview=False):
    """Read a full layout or convert the legacy single-value form."""
    if "layout" in raw:
        layout = raw["layout"]
        if not isinstance(layout, dict):
            raise InvalidLayout("Das Layout der Benachrichtigung ist ungültig.")
        name = "Vorschau" if preview else raw.get("name", layout.get("name"))
        document = normalize_document(layout | {"name": name, "duration": 0})
        if raw.get("layout_follows_trigger") is True:
            reading = next((region for region in document["regions"] if region["id"] == "reading"
                            and region["type"] == "text"), None)
            if reading is None:
                raise InvalidLayout("Für den Auslöser fehlt das Messwertfeld im Layout.")
            reading["entity"] = _warning_entity(raw.get("entity"), allow_empty=preview)
        return document
    entity = _warning_entity(raw.get("entity"))
    return normalize_document({
        "name": "Vorschau" if preview else raw.get("name"), "background": raw.get("background"), "regions": [{
            "id": "reading", "type": "text", "box": [0, 0, 52, 16], "entity": entity,
            "color": raw.get("color"), "font": raw.get("font"), "decimals": raw.get("decimals"),
            **{field: raw[field] for field in UNIT_FORMAT_FIELDS if field in raw},
        }],
    })


def normalize_warning(raw):
    """Validate a warning's condition and layout together."""
    key = raw.get("id")
    if not isinstance(key, str) or not IDENTIFIER.fullmatch(key) or not key.startswith("tcw-"):
        raise InvalidLayout("Die Benachrichtigung hat keine gültige ID.")
    operator, threshold = raw.get("operator"), raw.get("threshold")
    if operator not in OPERATORS or not isinstance(threshold, str) or not threshold.strip() or len(threshold) > 120:
        raise InvalidLayout("Gib einen Vergleichswert für die Warnung ein.")
    threshold = threshold.strip()
    if operator != "equals" and not NUMERIC_TEXT.fullmatch(threshold):
        raise InvalidLayout("Für Grösser als oder Kleiner als brauchst du einen Zahlenwert.")
    if operator != "equals":
        try:
            Decimal(threshold)
        except InvalidOperation as err:
            raise InvalidLayout("Der eingegebene Zahlenwert ist zu gross.") from err
    end, seconds = raw.get("end"), raw.get("seconds")
    if end not in END_MODES or type(seconds) is not int or not 1 <= seconds <= 86400:
        raise InvalidLayout("Wähle ein Ende und gib eine Dauer von 1 bis 86400 Sekunden ein.")
    if type(raw.get("enabled")) is not bool or type(raw.get("wake")) is not bool:
        raise InvalidLayout("Die Schalter der Benachrichtigung sind ungültig.")
    entity = _warning_entity(raw.get("entity"))
    follows_trigger = raw.get("layout_follows_trigger", "layout" not in raw)
    if type(follows_trigger) is not bool:
        raise InvalidLayout("Die Datenbindung des Benachrichtigungslayouts ist ungültig.")
    document = warning_layout(raw)
    sound = normalize_sound(raw.get("sound", ""))
    speech = normalize_speech(raw.get("speech")) if sound == SPEECH else ""
    display = _normalize_channel(raw.get("display_timing", {"mode": "always"}), allow_off=True)
    audio = _normalize_channel(raw.get("sound_timing", {"mode": "always"}), allow_off=False) if sound else {"mode": "always", "windows": []}
    if not sound and display["mode"] == "off":
        raise InvalidLayout("Aktiviere die Anzeige oder wähle einen Ton für die Benachrichtigung.")
    if display["mode"] != "off" and not document["regions"]:
        raise InvalidLayout("Füge der Anzeige der Benachrichtigung mindestens ein Element hinzu.")
    return {"id": key, "entity": entity, "operator": operator, "threshold": threshold, "end": end,
            "sound": sound, "display_timing": display, "sound_timing": audio,
            **({"speech": speech} if speech else {}),
            "seconds": seconds, "enabled": raw["enabled"], "wake": raw["wake"],
            "layout": document, "layout_follows_trigger": follows_trigger}


def condition(warning, reading):
    """Return None if the reading cannot establish whether the condition holds."""
    if reading is None or reading[0] in ("unknown", "unavailable", ""):
        return None
    raw = reading[0]
    if warning["operator"] == "equals":
        return raw == warning["threshold"]
    if not NUMERIC_TEXT.fullmatch(raw):
        return None
    try:
        value, limit = Decimal(raw), Decimal(warning["threshold"])
    except InvalidOperation:
        return None
    return value > limit if warning["operator"] == "above" else value < limit


def evaluate(warning, previous, reading, now):
    """Retain the activation until its selected end and rearm on a reliable clear."""
    if not warning["enabled"]:
        return {}
    matches = condition(warning, reading)
    status = dict(previous)
    if matches is False and (status.get("ended") or warning["end"] == "condition"):
        return {}
    if matches is True and not status:
        status = {"started": now}
    if status and not status.get("ended") and warning["end"] == "duration" and now >= status["started"] + warning["seconds"]:
        return {} if matches is False else status | {"ended": True}
    return status
