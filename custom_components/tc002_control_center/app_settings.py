"""Read and validate the settings described by native apps and Berry scripts."""

import math
import re

from .client import AwtrixError
from .model import IDENTIFIER, InvalidLayout

FIELD = re.compile(r"[A-Za-z0-9_-]{1,64}(?:\.[A-Za-z0-9_-]{1,64})?")
DAY_NAMES = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
FIELD_TYPES = {"bool", "select", "color", "days", "number", "slider", "text"}


def configurable(row):
    return (row.get("present", True) and row.get("origin") in ("builtin", "script")
            and row.get("config") is True and IDENTIFIER.fullmatch(row["name"]) is not None)


def config_path(row):
    prefix = "apps/builtin" if row["origin"] == "builtin" else "apps"
    return f"{prefix}/{row['name']}/config"


def _number(value):
    return type(value) in (int, float) and -1e100 <= value <= 1e100 and math.isfinite(value)


def _value(field, value):
    kind = field["type"]
    if kind == "bool" and type(value) is bool:
        return value
    if kind == "select" and isinstance(value, str) and value in field["options"]:
        return value
    if kind == "color" and ((type(value) is int and 0 <= value <= 0xFFFFFF)
                             or (value is None and field["nullable"])):
        return value
    if kind == "days" and isinstance(value, list) and len(value) <= 7 and all(
            isinstance(day, str) and day in DAY_NAMES for day in value) and len(set(value)) == len(value):
        return [day for day in DAY_NAMES if day in value]
    if kind in ("number", "slider") and _number(value) and field.get("min", -math.inf) <= value <= field.get("max", math.inf):
        return value
    if kind == "text" and isinstance(value, str) and len(value.encode("utf-8", "surrogatepass")) <= field.get("maxlen", 4096):
        return value
    raise InvalidLayout(f"Der Wert für «{field.get('label') or field['key']}» ist ungültig.")


def normalize_config(raw, row):
    name, origin = row["name"], row["origin"]
    if not isinstance(raw, dict) or raw.get("name") != name or not isinstance(raw.get("fields"), list):
        raise AwtrixError("protocol", "Die Uhr hat keine gültigen App-Einstellungen gesendet.")
    fields = []
    seen = set()
    for item in raw["fields"]:
        if not isinstance(item, dict):
            continue
        key, kind = item.get("key"), item.get("type")
        if (not isinstance(key, str) or not FIELD.fullmatch(key) or key in seen
                or not isinstance(kind, str) or kind not in FIELD_TYPES):
            continue
        path = key.split(".") if origin == "builtin" else [key]
        if origin == "builtin" and item.get("path") != path:
            continue
        field = {"key": key, "type": kind, "path": path}
        for text in ("label", "group", "help", "hint", "unit"):
            if isinstance(item.get(text), str):
                field[text] = item[text][:256]
        if kind == "select":
            options = item.get("options")
            if not isinstance(options, list) or not options or not all(isinstance(option, str) for option in options):
                continue
            field["options"] = list(dict.fromkeys(options))
        if kind == "color":
            field["nullable"] = item.get("nullable") is True
        if kind in ("number", "slider"):
            for constraint in ("min", "max", "step"):
                limit = item.get(constraint)
                if _number(limit) and (constraint != "step" or limit > 0):
                    field[constraint] = limit
        if kind == "text" and type(item.get("maxlen")) is int and 0 <= item["maxlen"] <= 4096:
            field["maxlen"] = item["maxlen"]
        if "value" not in item:
            continue
        try:
            field["value"] = _value(field, item["value"])
        except InvalidLayout:
            continue
        seen.add(key)
        fields.append(field)
    return {"name": name, "origin": origin, "title": (row.get("meta") or {}).get("name") or name,
            "fields": fields, "omitted": len(raw["fields"]) - len(fields)}


def config_values(config):
    return {field["key"]: field["value"] for field in config["fields"]}


def normalize_builtin_backup(raw):
    if not isinstance(raw, dict):
        raise InvalidLayout("Die gesicherten Einstellungen der eingebauten Apps sind ungültig.")
    for name, fields in raw.items():
        if not isinstance(name, str) or not IDENTIFIER.fullmatch(name) or not isinstance(fields, dict):
            raise InvalidLayout("Die Sicherung enthält eine ungültige eingebaute App.")
        for key, value in fields.items():
            scalar = value is None or type(value) is bool or _number(value) or (isinstance(value, str) and len(value) <= 4096)
            days = isinstance(value, list) and len(value) <= 7 and all(isinstance(day, str) and day in DAY_NAMES for day in value)
            if not isinstance(key, str) or not FIELD.fullmatch(key) or not (scalar or days):
                raise InvalidLayout("Die Sicherung enthält einen ungültigen Wert für eine eingebaute App.")
    return raw


def prepare_patch(config, changes):
    fields = {field["key"]: field for field in config["fields"]}
    if changes.keys() - fields.keys():
        raise InvalidLayout("Mindestens eine App-Einstellung ist auf der Uhr nicht verfügbar.")
    patch = {}
    for key, value in changes.items():
        field = fields[key]
        normalized = _value(field, value)
        if normalized == field["value"]:
            continue
        target = patch
        for part in field["path"][:-1]:
            target = target.setdefault(part, {})
            if not isinstance(target, dict):
                raise InvalidLayout("Die Uhr meldet widersprüchliche App-Einstellungen.")
        last = field["path"][-1]
        if last in target:
            raise InvalidLayout("Die Uhr meldet widersprüchliche App-Einstellungen.")
        target[last] = normalized
    return patch
