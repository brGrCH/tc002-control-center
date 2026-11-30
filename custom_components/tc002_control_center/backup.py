"""Versioned configuration backups and resumable restore operations."""

from copy import deepcopy
from datetime import datetime, timezone
from functools import partial
import json
import re
from time import monotonic
from uuid import uuid4

from homeassistant.helpers.storage import Store

from .app_settings import configurable, config_path, config_values, normalize_builtin_backup, prepare_patch
from .client import AwtrixError
from .const import DOMAIN
from .indicators import indicator_off, parse_indicator, parse_indicators
from .inputs import ENTITY_ACTIONS, normalize_bindings, normalize_profiles
from .icon_pixels import ICON_KEY, MAX_LIBRARY_ICONS, normalize_bitmap
from .model import ENTITY_ID, IDENTIFIER, InvalidLayout, normalize_document, normalize_palettes
from .rotation import MAX_DURATION_MS, TIMING_FIELDS, timing_patch
from .schedule import default_plan, normalize_plan
from .templates import MAX_TEMPLATES, normalize_file
from .warnings import normalize_warning

FORMAT = "tc002-control-center-backup"
PACKAGE_FORMAT = "tc002-control-center-package"
VERSION = 2
MAX_BACKUP_BYTES = 32 * 1024 * 1024
APP_KEY = re.compile(r"tc2-[0-9a-f]{24}")
TEMPLATE_KEY = re.compile(r"vorlage-[0-9a-f]{24}")
REFERENCE = re.compile(r"tc002_backup\.ref_[1-9][0-9]*")
SETTING_LIMITS = {"brightness": 255, "volume": 100, "alertVolume": 100,
                  "appDurationMs": MAX_DURATION_MS, "transitionDurationMs": MAX_DURATION_MS}
BOOLEAN_SETTINGS = ("autoTransition", "blockNavigation")
NATIVE_SETTINGS = (*SETTING_LIMITS, *BOOLEAN_SETTINGS, "transitionEffect")


def _mapping(value):
    if not isinstance(value, dict):
        raise InvalidLayout("Eine Einstellung in der Sicherung ist ungültig.")
    return value


def _app_names(value):
    if not isinstance(value, list) or any(not isinstance(name, str) or not IDENTIFIER.fullmatch(name) for name in value):
        raise InvalidLayout("Die gesicherte Rotation enthält ungültige App-IDs.")
    return list(value)


def _normalize_native(raw, plan):
    if raw is None:
        return None
    native = _mapping(raw)
    settings = _mapping(native.get("settings"))
    if not settings or settings.keys() - set(NATIVE_SETTINGS):
        raise InvalidLayout("Die Sicherung enthält ungültige Uhr-Einstellungen.")
    for key, value in settings.items():
        if key in SETTING_LIMITS and (type(value) is not int or not 0 <= value <= SETTING_LIMITS[key]):
            raise InvalidLayout("Die Sicherung enthält einen ungültigen Einstellwert.")
        if key in BOOLEAN_SETTINGS and type(value) is not bool:
            raise InvalidLayout("Die Sicherung enthält einen ungültigen Schaltzustand.")
        if key == "transitionEffect" and (not isinstance(value, str) or not 1 <= len(value) <= 32):
            raise InvalidLayout("Die Sicherung enthält einen ungültigen Übergang.")
    if type(native.get("power")) is not bool:
        raise InvalidLayout("Der gesicherte Display-Zustand ist ungültig.")
    indicators = {}
    for number, raw_row in _mapping(native.get("manual_indicators", {})).items():
        row = parse_indicator(raw_row)
        if (number not in ("1", "2", "3") or not row or (row["on"] and row["color"] == "#000000")
                or plan["indicators"].get(number, {}).get("enabled")):
            raise InvalidLayout("Die Sicherung enthält einen ungültigen manuellen Indikatorzustand.")
        indicators[number] = row
    return {"settings": dict(settings), "power": native["power"], "known": _app_names(native.get("known")),
            "builtin_configs": normalize_builtin_backup(native.get("builtin_configs", {})),
            "order": _app_names(native.get("order")), "disabled": _app_names(native.get("disabled")),
            "manual_indicators": indicators}


def normalize_snapshot(raw, *, enforce_weekly_limit=True):
    raw = _mapping(raw)
    apps = {}
    for key, record in _mapping(raw.get("apps")).items():
        if not APP_KEY.fullmatch(key):
            raise InvalidLayout("Die Sicherung enthält eine ungültige App-ID.")
        record = _mapping(record)
        published = None if record.get("published") is None else normalize_document(record["published"])
        if published is not None and not published["regions"]:
            raise InvalidLayout("Eine veröffentlichte App in der Sicherung hat keine Elemente.")
        apps[key] = {"draft": normalize_document(record.get("draft")), "published": published}
    templates = _mapping(raw.get("templates"))
    if len(templates) > MAX_TEMPLATES or any(not TEMPLATE_KEY.fullmatch(key) for key in templates):
        raise InvalidLayout("Die Sicherung enthält ungültige Vorlagen.")
    templates = {key: normalize_file(file) | {"kind": "template"} for key, file in templates.items()}
    icons = _mapping(raw.get("icons", {}))
    if len(icons) > MAX_LIBRARY_ICONS or any(not ICON_KEY.fullmatch(key) for key in icons):
        raise InvalidLayout("Die Sicherung enthält ungültige Bibliotheks-Icons.")
    try:
        icons = {key: normalize_bitmap(bitmap) for key, bitmap in icons.items()}
    except ValueError as err:
        raise InvalidLayout(str(err)) from err
    warnings = {}
    for key, rule in _mapping(raw.get("warnings")).items():
        rule = _mapping(rule)
        if rule.get("id") != key:
            raise InvalidLayout("Eine gesicherte Benachrichtigung hat eine ungültige ID.")
        layout = _mapping(rule.get("layout"))
        warnings[key] = normalize_warning(rule | {"name": layout.get("name"), "layout": layout,
                                                  "layout_follows_trigger": rule.get("layout_follows_trigger", True)})
    plan = normalize_plan(_mapping(raw.get("plan")), enforce_weekly_limit=enforce_weekly_limit)
    mode = raw.get("brightness_mode")
    if mode not in ("fixed", "sensor") or (mode == "sensor" and not plan["sensor"]["entity"]):
        raise InvalidLayout("Der gesicherte Helligkeitsmodus ist ungültig.")
    visibility = _mapping(raw.get("schedule_visibility", {}))
    if any(not isinstance(key, str) or not IDENTIFIER.fullmatch(key) or type(value) is not bool
           for key, value in visibility.items()):
        raise InvalidLayout("Die gesicherte App-Sichtbarkeit ist ungültig.")
    extra = {}
    if raw.get("profiles"):
        extra["profiles"] = normalize_profiles(raw["profiles"])
    if raw.get("palettes"):
        extra["palettes"] = normalize_palettes(raw["palettes"])
    return {
        **extra, "apps": apps, "templates": templates, "icons": icons, "warnings": warnings, "plan": plan,
        "input_bindings": normalize_bindings(raw.get("input_bindings"), restore=True), "brightness_mode": mode,
        "schedule_visibility": dict(visibility),
        "native": _normalize_native(raw["native"], plan),
    }


def map_entities(snapshot, replace):
    """Copy the snapshot, walking only actual entity fields."""
    result = deepcopy(snapshot)

    def map_layout(document):
        for page in document.get("pages", []):
            map_layout(page)
        if rule := document.get("duration_when"):
            rule["entity"] = replace(rule["entity"], False)
        for field in ("hide_when_zero", "weather_entity"):
            if document.get(field):
                document[field] = replace(document[field], False)
        for region in document["regions"]:
            region["entity"] = replace(region["entity"], False)
            if region.get("secondary_entity"):
                region["secondary_entity"] = replace(region["secondary_entity"], False)
            for rule in region.get("rules", []):
                if "entity" in rule:
                    rule["entity"] = replace(rule["entity"], False)

    for app in result["apps"].values():
        for document in (app["draft"], app["published"]):
            if document is not None:
                map_layout(document)
    for template in result["templates"].values():
        for binding in template["bindings"]:
            binding["source"] = replace(binding["source"], False)
    plan = result["plan"]
    needs_lux = result["brightness_mode"] == "sensor" or any(
        rule["kind"] == "brightness" and rule["value"] == "sensor" for rule in plan["rules"]
    )
    plan["sensor"]["entity"] = replace(plan["sensor"]["entity"], needs_lux)
    control = plan["power_control"]
    control["entity"] = replace(control["entity"], control["mode"] != "schedule")
    for rule in plan.get("visibility_rules", []):
        for condition in rule["conditions"]:
            condition["entity"] = replace(condition["entity"], True)
    for indicator in plan.get("indicators", {}).values():
        for rule in indicator["rules"]:
            rule["entity"] = replace(rule["entity"], True)
    for warning in result["warnings"].values():
        warning["entity"] = replace(warning["entity"], True)
        for condition in warning.get("conditions", []):
            condition["entity"] = replace(condition["entity"], True)
        map_layout(warning["layout"])
    def map_binding(binding):
        if binding["action"] in ENTITY_ACTIONS:
            binding["target"] = replace(binding["target"], True)
        for step in binding.get("actions", []):
            map_binding(step)

    for bindings in (result["input_bindings"], *result.get("profiles", {}).get("inputs", {}).values()):
        for binding in bindings.values():
            map_binding(binding)
    return result


def export_file(snapshot, read_state, include_entities):
    references = {}

    def replace(entity, required):
        if not entity:
            return ""
        if entity not in references:
            state = read_state(entity)
            attributes = state.attributes if state else {}
            references[entity] = {
                "key": f"tc002_backup.ref_{len(references) + 1}", "source": entity if include_entities else "",
                "domain": entity.split(".", 1)[0], "unit": str(attributes.get("unit_of_measurement") or "")[:32],
                "device_class": str(attributes.get("device_class") or "")[:64], "required": required,
            }
        references[entity]["required"] |= required
        return references[entity]["key"]

    config = map_entities(snapshot, replace)
    return {"format": FORMAT, "version": VERSION, "created": datetime.now(timezone.utc).isoformat(),
            "config": config, "references": list(references.values())}


def read_file(raw):
    raw = _mapping(raw)
    if (raw.get("format") not in (FORMAT, PACKAGE_FORMAT) or type(raw.get("version")) is not int
            or raw["version"] not in (1, VERSION)):
        raise InvalidLayout("Diese Datei ist keine unterstützte Gesamtsicherung.")
    references = raw.get("references")
    if not isinstance(references, list):
        raise InvalidLayout("Die Entitätszuordnung der Sicherung ist ungültig.")
    normalized = {}
    for item in references:
        item = _mapping(item)
        key, source, domain = item.get("key"), item.get("source"), item.get("domain")
        unit, device_class = item.get("unit"), item.get("device_class")
        if (not isinstance(key, str) or not REFERENCE.fullmatch(key) or key in normalized
                or not isinstance(source, str) or len(source) > 255 or (source and not ENTITY_ID.fullmatch(source))
                or not isinstance(domain, str) or not re.fullmatch(r"[a-z0-9_]{1,64}", domain)
                or not isinstance(unit, str) or len(unit) > 32 or not isinstance(device_class, str) or len(device_class) > 64):
            raise InvalidLayout("Ein gesicherter Entitäts-Platzhalter ist ungültig.")
        normalized[key] = {"key": key, "source": source, "domain": domain, "unit": unit,
                           "device_class": device_class, "required": False}

    config = _mapping(raw.get("config"))
    if raw["version"] == 1:
        _mapping(config.get("native"))
    # Entity validation for input actions depends on the original domain.
    for binding in _mapping(config.get("input_bindings")).values():
        item = _mapping(binding)
        if item.get("action") in ("toggle_entity", "run_script"):
            ref = normalized.get(item.get("target")) if isinstance(item.get("target"), str) else None
            if not ref:
                raise InvalidLayout("Eine Tastenbelegung verweist auf eine unbekannte Entität.")
    # Normalization uses valid placeholder entity IDs, including input-action domains.
    proxies = {key: f"{ref['domain']}.{key.replace('.', '_')}" for key, ref in normalized.items()}
    inverse = {value: key for key, value in proxies.items()}

    def use_proxy(key, required):
        if not key:
            return key
        if not isinstance(key, str) or key not in proxies:
            raise InvalidLayout("Eine Einstellung verweist auf eine Entität ausserhalb der Zuordnung.")
        return proxies[key]

    try:
        config = normalize_snapshot(map_entities(config, use_proxy))
    except (KeyError, AttributeError, IndexError, TypeError) as err:
        raise InvalidLayout("Die Struktur der Sicherungsdatei ist ungültig.") from err

    if raw["format"] == PACKAGE_FORMAT:
        if (raw["version"] != VERSION or len(config["apps"]) != 1 or config["native"] is not None
                or config["templates"] or config["icons"] or config["input_bindings"] or config.get("profiles")):
            raise InvalidLayout("Ein App-Paket muss genau eine App und die ausgewählten Regeln enthalten.")

    def restore_reference(proxy, required):
        if not proxy:
            return proxy
        key = inverse[proxy]
        normalized[key]["required"] |= required
        return key

    return map_entities(config, restore_reference), normalized


def preview_file(raw, states):
    config, references = read_file(raw)
    native = config["native"]
    available = {state.entity_id: state for state in states}
    for item in references.values():
        source, domain = item["source"], item["domain"]
        if source in available:
            item["suggestion"] = source
            continue
        hints = {"device_class": item["device_class"], "unit_of_measurement": item["unit"]}
        has_hints = any(hints.values())
        matches = [key for key, state in available.items() if has_hints and key.startswith(f"{domain}.")
                   and all(not hint or state.attributes.get(attr) == hint for attr, hint in hints.items())]
        item["suggestion"] = matches[0] if len(matches) == 1 else ""
    package = raw["format"] == PACKAGE_FORMAT
    package_name = next(iter(config["apps"].values()))["draft"]["name"] if package else None
    return {"references": list(references.values()),
            "scope": "package" if package else "configuration" if native is None else "complete",
            **({"app": package_name} if package else {}),
            "manual_indicators": len((native or {}).get("manual_indicators", {})), "counts": {
        "apps": len(config["apps"]), "published": sum(bool(app["published"]) for app in config["apps"].values()),
        "templates": len(config["templates"]), "icons": len(config["icons"]),
        "plans": (len(config["plan"]["rules"]) + len(config["plan"].get("visibility_rules", []))
                  + sum(len(indicator["rules"]) for indicator in config["plan"].get("indicators", {}).values())),
        "warnings": len(config["warnings"]), "inputs": len(config["input_bindings"]),
        "builtin_configs": len((native or {}).get("builtin_configs", {})),
    }}


def resolve_file(raw, choices):
    config, references = read_file(raw)
    if choices.keys() != references.keys():
        raise InvalidLayout("Bestätige zuerst die Entitätszuordnung der Sicherung.")
    for key, entity in choices.items():
        if (not isinstance(entity, str) or len(entity) > 255 or (entity and not ENTITY_ID.fullmatch(entity))
                or (not entity and references[key]["required"]) or REFERENCE.fullmatch(entity)):
            raise InvalidLayout("Ordne alle benötigten Entitäten einer gültigen Home-Assistant-Entität zu.")
    return normalize_snapshot(map_entities(config, lambda key, required: choices[key] if key else ""))


def native_snapshot(settings, power, inventory):
    rows = [row for row in inventory if row.get("origin") != "module"]
    return {
        "settings": {key: settings[key] for key in NATIVE_SETTINGS if key in settings}, "power": power,
        "known": list(dict.fromkeys(row["name"] for row in rows)),
        "order": [row["name"] for row in sorted((row for row in rows if type(row.get("slot")) is int),
                                               key=lambda row: row["slot"])],
        "disabled": list(dict.fromkeys(row["name"] for row in rows if row.get("enabled") is False)),
    }


def restored_order(saved, current, retire):
    known = set(saved["known"]) | set(saved["order"]) | set(saved["disabled"])
    return {
        "order": [name for name in saved["order"] if name not in retire]
                 + [name for name in current["order"] if name not in known and name not in retire],
        "disabled": [name for name in dict.fromkeys(saved["disabled"] + [
            name for name in current["disabled"] if name not in known
        ]) if name not in retire],
    }


class BackupManager:
    """Keep the device update journal separate from the committed HA configuration."""

    def __init__(self, runtime):
        self.runtime = runtime
        self._uploads = {}
        self.pending = None
        self.previous = None
        self._store = Store(runtime.hass, 1, f"{DOMAIN}.{runtime.entry.entry_id}.backup", private=True, atomic_writes=True)

    async def async_start(self):
        data = await self._store.async_load() or {}
        self.pending = data.get("pending")
        self.previous = data.get("previous")

    def state(self):
        return {"pending": self.pending is not None, "previous": self.previous is not None,
                "started": self.pending.get("started") if self.pending else None}

    async def _set(self, pending, previous):
        await self._store.async_save({"pending": pending, "previous": previous})
        self.pending, self.previous = pending, previous

    async def _read_native_snapshot(self, plan, target):
        runtime = self.runtime
        await runtime._read_clock()
        await runtime._read_settings()
        await runtime._read_inventory()
        target_native = target["native"] if target is not None else None
        indicator_numbers = None
        if target_native is not None:
            # Rules in the new plan can replace a previously manual state after commit.
            indicator_numbers = set(target_native.get("manual_indicators", {})) | {
                number for number, config in target["plan"].get("indicators", {}).items() if config["enabled"]
            }
        rows = parse_indicators(runtime.device.get("indicators"))
        if (indicator_numbers is None or indicator_numbers) and "indicators" in runtime.device and not rows:
            raise AwtrixError("protocol", "Die Uhr meldet keine gültigen Indikatorzustände.")
        indicators = {number: row for number, row in zip(("1", "2", "3"), rows)
                      if (indicator_numbers is None or number in indicator_numbers)
                      and not plan["indicators"].get(number, {}).get("enabled")}
        configs = {}
        target_configs = None if target_native is None else target_native.get("builtin_configs", {})
        for row in runtime.inventory:
            name = row["name"]
            if (row.get("origin") == "builtin" and name not in configs and configurable(row)
                    and (target_configs is None or name in target_configs)):
                values = config_values(await runtime._read_app_config(row))
                if target_configs is not None:
                    values = {key: value for key, value in values.items() if key in target_configs[name]}
                configs[name] = values
        native = _normalize_native(
            native_snapshot(runtime._settings, runtime.device.get("matrixPower"), runtime.inventory)
            | {"builtin_configs": configs, "manual_indicators": indicators}, plan,
        )
        if target_native is not None:
            native["settings"] = {key: value for key, value in native["settings"].items() if key in target_native["settings"]}
        return native

    async def _snapshot(self, *, include_native=True, for_rollback=False, target=None):
        runtime = self.runtime
        busy_apps = any(record.get("operation") for record in runtime.records.values())
        if for_rollback and busy_apps:
            raise InvalidLayout("Schliesse zuerst offene App-Übertragungen oder Löschungen ab.")
        # Export stored drafts and committed publications even during a device operation.
        # Preserve already stored plans in exports and rollback snapshots.
        snapshot = await runtime.hass.async_add_executor_job(partial(normalize_snapshot, enforce_weekly_limit=False), {
            "apps": runtime.records, "templates": runtime.templates, "icons": runtime.icons, "warnings": runtime.warnings,
            "plan": runtime.plan, "input_bindings": runtime.input_bindings, "brightness_mode": runtime._mode,
            "schedule_visibility": runtime._schedule_visibility, "native": None,
            "profiles": getattr(runtime, "profiles", {}), "palettes": getattr(runtime, "palettes", {}),
        })
        if include_native and not (self.pending or busy_apps):
            try:
                snapshot["native"] = await self._read_native_snapshot(snapshot["plan"], target)
            except (AwtrixError, InvalidLayout):
                if for_rollback:
                    raise
        elif for_rollback:
            await runtime._read_clock()
            await runtime._read_inventory()
        if for_rollback:
            snapshot["runtime"] = {"plan_applied": deepcopy(runtime._applied),
                                   "warning_states": deepcopy(runtime._warning_states),
                                   "last_brightness": runtime._last_brightness}
        return snapshot

    async def async_export(self, include_entities, *, include_native=True):
        async with self.runtime._lock:
            self.runtime._ensure_active(allow_backup=True)
            snapshot = await self._snapshot(include_native=include_native)
        states = {state.entity_id: state for state in self.runtime.hass.states.async_all()}
        return await self.runtime.hass.async_add_executor_job(export_file, snapshot, states.get, include_entities)

    async def async_preview(self, shared):
        self.runtime._ensure_active()
        return await self.runtime.hass.async_add_executor_job(preview_file, shared, self.runtime.hass.states.async_all())

    def _expire_uploads(self):
        now = monotonic()
        self._uploads = {key: entry for key, entry in self._uploads.items() if entry["expires"] > now}

    def _upload_entry(self, token, owner):
        self._expire_uploads()
        entry = self._uploads.get(token)
        if entry is None or entry["owner"] != owner:
            raise InvalidLayout("Lade die Sicherungsdatei erneut.")
        return entry

    async def async_upload(self, token, owner, text, final):
        self.runtime._ensure_active()
        if len(text) > 262144:
            raise InvalidLayout("Ein Teil der Sicherungsdatei ist zu gross.")
        if token is None:
            self._expire_uploads()
            self._uploads = {key: entry for key, entry in self._uploads.items() if entry["owner"] != owner}
            if len(self._uploads) >= 4:
                raise InvalidLayout("Es werden bereits mehrere Sicherungsdateien geprüft.")
            token = uuid4().hex
            self._uploads[token] = {"owner": owner, "parts": [], "size": 0, "expires": monotonic() + 900}
        entry = self._upload_entry(token, owner)
        if "parts" not in entry:
            raise InvalidLayout("Diese Sicherungsdatei wurde bereits vollständig geladen.")
        try:
            entry["size"] += len(text.encode("utf-8"))
        except UnicodeEncodeError:
            del self._uploads[token]
            raise InvalidLayout("Die Sicherungsdatei enthält ungültige Zeichen.") from None
        if entry["size"] > MAX_BACKUP_BYTES:
            del self._uploads[token]
            raise InvalidLayout("Die Sicherungsdatei ist grösser als 32 MiB.")
        entry["parts"].append(text)
        if not final:
            return {"token": token}
        try:
            states = self.runtime.hass.states.async_all()
            shared, inspection = await self.runtime.hass.async_add_executor_job(
                self._inspect_parts, entry.pop("parts"), states,
            )
        except (ValueError, RecursionError):
            self._uploads.pop(token, None)
            raise InvalidLayout("Die Sicherungsdatei enthält keine gültige TC002-Sicherung.") from None
        self.runtime._ensure_active()
        self._upload_entry(token, owner)
        entry["shared"] = shared
        return {"token": token, "inspection": inspection}

    @staticmethod
    def _inspect_parts(parts, states):
        shared = json.loads("".join(parts).lstrip("\ufeff"))
        return shared, preview_file(shared, states)

    def uploaded_backup(self, token, owner):
        entry = self._upload_entry(token, owner)
        if "shared" not in entry:
            raise InvalidLayout("Die Sicherungsdatei wurde noch nicht vollständig geladen.")
        return entry["shared"]

    def discard_upload(self, token):
        self._uploads.pop(token, None)

    @staticmethod
    def _published(snapshot):
        return {key for key, item in snapshot["apps"].items() if item["published"]}

    def _job(self, snapshot, before, retire, *, preserve_previous=False):
        return {"target": snapshot, "before": before, "retire": sorted(retire), "preserve_previous": preserve_previous,
                "started": datetime.now(timezone.utc).isoformat()}

    async def async_export_package(self, key, selection, include_entities):
        runtime = self.runtime
        async with runtime._lock:
            runtime._ensure_active()
            if key not in runtime.records:
                raise InvalidLayout("Speichere den Entwurf vor dem Teilen als Paket.")
            app = runtime.records[key]
            warnings = selection.get("warnings", [])
            indicators = selection.get("indicators", [])
            if (not isinstance(warnings, list) or any(not isinstance(item, str) for item in warnings)
                    or not isinstance(indicators, list) or any(item not in ("1", "2", "3") for item in indicators)):
                raise InvalidLayout("Wähle die gewünschten Regeln für das Paket.")
            plan = default_plan()
            draft = dict(app["draft"])
            if selection.get("visibility", True):
                plan["visibility_rules"] = [rule for rule in runtime.plan.get("visibility_rules", []) if rule["app"] == key]
            else:
                draft.pop("hide_when_zero", None)
            plan["indicators"] = {number: config for number, config in runtime.plan.get("indicators", {}).items()
                                  if number in indicators}
            shared = normalize_snapshot({
                "apps": {key: {"draft": draft, "published": None}}, "plan": plan, "brightness_mode": "fixed",
                "native": None, "templates": {}, "input_bindings": {},
                "warnings": {item: warning for item, warning in runtime.warnings.items() if item in warnings},
                "palettes": {name: palette for name, palette in runtime.palettes.items() if name == draft.get("palette")},
            })
            return export_file(shared, runtime.hass.states.get, include_entities) | {"format": PACKAGE_FORMAT}

    async def _import_package(self, snapshot):
        runtime = self.runtime
        async with runtime._lock:
            runtime._ensure_active()
            source, app = next(iter(snapshot["apps"].items()))
            new_key = f"tc2-{uuid4().hex[:24]}"
            plan = deepcopy(runtime.plan)
            plan["visibility_rules"].extend(rule | {"app": new_key} for rule in snapshot["plan"]["visibility_rules"]
                                            if rule["app"] == source)
            indicators = plan["indicators"]
            for number, config in snapshot["plan"]["indicators"].items():
                if number in indicators:
                    if len(indicators[number]["rules"]) + len(config["rules"]) > 6:
                        raise InvalidLayout("Ein Indikator hat bereits zu viele Regeln für dieses Paket.")
                    if indicators[number]["enabled"]:
                        raise InvalidLayout("Deaktiviere den betroffenen automatischen Indikator vor dem Paketimport.")
                    indicators[number]["rules"].extend(config["rules"])
                else:
                    indicators[number] = config | {"enabled": False}
            plan = normalize_plan(plan, enforce_weekly_limit=False)
            warnings = dict(runtime.warnings)
            for item in snapshot["warnings"].values():
                key = f"tcw-{uuid4().hex[:24]}"
                warnings[key] = item | {"id": key, "enabled": False}
            palettes = dict(runtime.palettes)
            draft = dict(app["draft"])
            for name, colors in snapshot.get("palettes", {}).items():
                target = name
                if palettes.get(name) not in (None, colors):
                    target = f"{name[:29]} {uuid4().hex[:8]}"
                palettes[target] = colors
                if draft.get("palette") == name:
                    draft["palette"] = target
            palettes = normalize_palettes(palettes)
            before = (runtime.plan, runtime.plan_revision, runtime.warnings, runtime.warning_revision, runtime.palettes)
            runtime.plan, runtime.warnings, runtime.palettes = plan, warnings, palettes
            runtime.plan_revision += 1
            runtime.warning_revision += 1
            try:
                await runtime._write(runtime.records | {new_key: {"draft": draft, "published": None, "revision": 1}})
            except OSError:
                runtime.plan, runtime.plan_revision, runtime.warnings, runtime.warning_revision, runtime.palettes = before
                raise
            runtime._watch_entities()
        return runtime.get_state()

    async def async_restore(self, shared, choices):
        runtime = self.runtime
        snapshot = await runtime.hass.async_add_executor_job(resolve_file, shared, choices)
        if shared["format"] == PACKAGE_FORMAT:
            return await self._import_package(snapshot)
        async with runtime._lock:
            runtime._ensure_active()
            before = await self._rollback_snapshot(snapshot)
            await self._check_settings(snapshot)
            owned = self._published(before)
            retire = owned - self._published(snapshot)
            self._check_app_collisions(snapshot, owned, retire)
            await self._set(self._job(snapshot, before, retire), self.previous)
            await self._apply()
        return runtime.get_state()

    async def async_resume(self):
        runtime = self.runtime
        async with runtime._lock:
            runtime._ensure_active(allow_backup=True)
            if not self.pending:
                raise InvalidLayout("Es gibt keine unterbrochene Wiederherstellung.")
            await self._apply()
        return runtime.get_state()

    async def async_rollback(self):
        runtime = self.runtime
        async with runtime._lock:
            runtime._ensure_active(allow_backup=True)
            if self.pending:
                original = self.pending["before"]
                retire = (set(self.pending["retire"]) | self._published(self.pending["target"])) - self._published(original)
                await self._set(self._job(original, original, retire, preserve_previous=True), self.previous)
            elif self.previous:
                previous = self.previous
                before = await self._rollback_snapshot(previous)
                await self._check_settings(previous)
                owned = self._published(before)
                retire = owned - self._published(previous)
                self._check_app_collisions(previous, owned, retire)
                await self._set(self._job(previous, before, retire), previous)
            else:
                raise InvalidLayout("Es gibt keinen vorherigen Stand zur Wiederherstellung.")
            await self._apply()
        return runtime.get_state()

    async def _rollback_snapshot(self, target):
        return await self._snapshot(for_rollback=True, include_native=target["native"] is not None, target=target)

    def _check_app_collisions(self, snapshot, owned, retire):
        for key in snapshot["apps"].keys() | retire:
            if self.runtime._pushed_app_present(key) and key not in owned:
                raise InvalidLayout("Eine App-ID der Sicherung ist bereits durch eine andere App auf der Uhr belegt.")

    async def _check_settings(self, snapshot):
        runtime = self.runtime
        native = snapshot["native"]
        if native is None:
            return {}
        if native.get("manual_indicators") and not parse_indicators(runtime.device.get("indicators")):
            raise AwtrixError("protocol", "Die Uhr meldet keine gültigen Indikatorzustände.")
        requested = native["settings"]
        if requested.keys() - runtime._settings.keys():
            raise InvalidLayout("Die Firmware dieser Uhr unterstützt nicht alle gesicherten Einstellungen.")
        timing = {key: requested[key] for key in TIMING_FIELDS if key in requested}
        if timing:
            if not runtime._transitions:
                await runtime._read_transitions()
            timing_patch(timing, runtime._transitions)
        patches = {}
        for name, changes in native.get("builtin_configs", {}).items():
            row = runtime._configurable_app(name, builtin_only=True)
            config = await runtime._read_app_config(row)
            if patch := prepare_patch(config, changes):
                patches[config_path(row)] = patch
        return patches

    async def _restore_indicator(self, number, target):
        runtime = self.runtime
        rows = parse_indicators(runtime.device.get("indicators"))
        if not rows:
            raise AwtrixError("protocol", "Die Uhr meldet keine gültigen Indikatorzustände.")
        index = int(number) - 1
        current = rows[index]
        if current == target:
            return
        payload = {key: value for key, value in target.items() if key != "on"}
        if not target["on"]:
            if current["color"] != target["color"]:
                # Firmware only remembers a new nonzero color by switching the light on.
                path = f"indicators/{number}"
                if target["color"] == "#000000":
                    await runtime.client.request("DELETE", path)
                else:
                    await runtime.client.request("PUT", path, payload)
            payload = indicator_off(target)
        await runtime._write_indicator(number, payload)
        verified = parse_indicators(runtime.device.get("indicators"))
        if not verified or verified[index] != target:
            raise AwtrixError("protocol", "Die Uhr hat die Änderung nicht eindeutig bestätigt.")

    async def _apply(self):
        runtime = self.runtime
        job = self.pending
        snapshot, retire = job["target"], set(job["retire"])
        await runtime._read_clock()
        await runtime._read_settings()
        await runtime._read_inventory()
        self._check_app_collisions(snapshot, self._published(job["before"]) | self._published(snapshot) | retire, retire)
        builtin_patches = await self._check_settings(snapshot)
        native = snapshot["native"]
        for key in sorted(retire):
            await runtime._remove_pushed_app(key)
        published_payloads = {}
        for key, record in snapshot["apps"].items():
            if record["published"]:
                document = record["published"]
                if document.get("pages") or document.get("duration_when") or document.get("palette"):
                    payload = await runtime.async_layout_payload(
                        runtime._app_page(document), palettes=snapshot.get("palettes", {}),
                    )
                else:
                    payload = await runtime.async_layout_payload(document)
                await runtime._put_pushed_app(key, payload)
                published_payloads[key] = payload
        await runtime._read_inventory()
        if native is not None:
            current = native_snapshot(runtime._settings, runtime.device.get("matrixPower"), runtime.inventory)
            order = restored_order(native, current, retire)
            if order != {"order": current["order"], "disabled": current["disabled"]}:
                await runtime.client.request("PUT", "apps/order", order)
            changed = {key: value for key, value in native["settings"].items() if runtime._settings[key] != value}
            if changed:
                await runtime._patch_settings(changed)
            for path, patch in builtin_patches.items():
                await runtime.client.request("PATCH", path, patch)
            await runtime._set_power(native["power"])
            for number, indicator in native.get("manual_indicators", {}).items():
                await self._restore_indicator(number, indicator)
            await runtime._read_inventory()
        await runtime._commit_restored_backup(snapshot, published_payloads)
        await self._set(None, self.previous if job.get("preserve_previous") else job["before"])
        runtime.error = None
        runtime.diagnostics.add_event("backup_restored")
        runtime._watch_entities()
        runtime._entity_changed(None)
