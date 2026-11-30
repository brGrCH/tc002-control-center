"""Versioned layout files and entity assignment for portable TC002 designs."""

from collections import Counter

from .model import ENTITY_ID, InvalidLayout, normalize_document, region_rules
from .measurement_units import convert
from .template_collection import BASIC_TEMPLATES, DESIGNED_TEMPLATES, READY_TEMPLATES

FORMAT = "tc002-layout"
VERSION = 1
MAX_TEMPLATES = 50


def _file(kind, document, bindings):
    return {"format": FORMAT, "version": VERSION, "kind": kind, "document": document, "bindings": bindings}


_TEMPLATE_DEFINITIONS = DESIGNED_TEMPLATES | BASIC_TEMPLATES | READY_TEMPLATES
_VARIANTS = {"co2-bar", "thermal-band", "rain-window", "hydro-meter", "signal-wave",
             "light-humidity", "dual-bars", "weather-trio", "comfort-zones", "triple-values", "home-duo", "chunky-large"}
_MERGED = {"battery-neon", "solar-battery-bars", "focus-pixel"}
_COMPARISONS = {"climate-duet", "climate-dual-bars", "air-humidity-bars", "solar-load-bars",
                "energy-dual", "temperature-zones", "power-compare", "light-humidity", "energy-meter",
                "dual-bars", "air-trio", "energy-trio", "weather-trio", "comfort-zones", "triple-values", "room-climate"}
_FEATURED = ("climate-dual-bars", "air-humidity-bars", "solar-load-bars", "energy-dual")
BUILTIN_TEMPLATES = {
    key: _file("template", normalize_document(definition["document"]), definition["bindings"])
    for key, definition in _TEMPLATE_DEFINITIONS.items()
}


def bundled_template(key, item):
    """Return metadata for the shipped version of a template."""
    return _TEMPLATE_DEFINITIONS.get(key) if item is BUILTIN_TEMPLATES.get(key) else None


def template_summaries(templates):
    summaries = {}
    for key, item in templates.items():
        summary = {"name": item["document"]["name"], "builtin": item is BUILTIN_TEMPLATES.get(key)}
        if summary["builtin"]:
            design = _TEMPLATE_DEFINITIONS[key]
            category = ("charts" if key == "reading-history" else design["category"])
            if category == "basics":
                category = "values"
            if key in _COMPARISONS:
                category = "comparison"
            summary.update(description=design["description"], intent=category, sources=len(item["bindings"]),
                           tier="merged" if key in _MERGED else "variant" if key in _VARIANTS else "start")
            if key in _FEATURED:
                summary["featured"] = _FEATURED.index(key) + 1
            if key in DESIGNED_TEMPLATES:
                text_regions = {region["id"] for region in item["document"]["regions"] if region["type"] == "text"}
                value_count = sum(bool(text_regions.intersection(binding["regions"])) for binding in item["bindings"])
                summary.update(designed=True, category=design["category"], value_count=value_count)
            else:
                summary["category"] = design["category"]
        summaries[key] = summary
    return summaries


def _metadata(state):
    attributes = state.attributes if state else {}
    return {"device_class": str(attributes.get("device_class") or "")[:64],
            "unit": str(attributes.get("unit_of_measurement") or "")[:32]}


def source_matches(binding, state):
    domain = binding.get("domain")
    if domain and state.entity_id.partition(".")[0] != domain:
        return False
    if binding.get("required") and (unit := binding.get("unit")):
        if convert(1, _metadata(state)["unit"], unit) is None:
            return False
    if binding.get("feature") == "hourly":
        features = state.attributes.get("supported_features")
        return type(features) is int and bool(features & 2)
    return True


def template_previews(templates):
    """Supply portable layouts and metadata for illustrative previews."""
    previews = {}
    for key, item in templates.items():
        design = bundled_template(key, item)
        excluded_fields = {"entity"} if design else {"rule", "rules", "entity"}
        previews[key] = {
            "document": item["document"] | {"regions": [
                {field: value for field, value in region.items() if field not in excluded_fields}
                for region in item["document"]["regions"]
            ]},
            "bindings": [{field: binding[field] for field in ("regions", "unit", "device_class")}
                         for binding in item["bindings"]],
            **({"examples": design["examples"]} if design else {}),
        }
    return previews


def entity_fields(document, prefix=""):
    """Address both the displayed value and each explicitly bound rule."""
    if rule := document.get("duration_when"):
        yield f"{prefix}duration/condition", (rule, "entity")
    for key in ("weather_entity", "hide_when_zero"):
        if key in document:
            yield f"{prefix}settings/{key}", (document, key)
    for index, page in enumerate(document.get("pages", []), start=1):
        yield from entity_fields(page, prefix=f"{index}/")
    for region in document["regions"]:
        yield f'{prefix}{region["id"]}', (region, "entity")
        if "secondary_entity" in region:
            yield f'{prefix}{region["id"]}/secondary', (region, "secondary_entity")
        for index, rule in enumerate(region_rules(region)):
            if "entity" in rule:
                yield f'{prefix}{region["id"]}:{index}', (rule, "entity")


def from_document(document, read_state, *, kind, include_entities):
    document = normalize_document(document)
    by_entity = {}
    for reference, (fields, key) in entity_fields(document):
        if entity := fields[key]:
            binding = by_entity.setdefault(entity, {
                "regions": [], "source": entity if include_entities else "", **_metadata(read_state(entity)),
            })
            binding["regions"].append(reference)
            fields[key] = ""
    return _file(kind, document, list(by_entity.values()))


def normalize_file(raw, *, include_entities=True):
    if (not isinstance(raw, dict) or raw.get("format") != FORMAT or type(raw.get("version")) is not int
            or raw["version"] != VERSION or raw.get("kind") not in ("app", "template")):
        raise InvalidLayout("Diese Datei ist kein unterstützter TC002-App- oder Vorlagenexport.")
    document = normalize_document(raw.get("document"))
    bindings = raw.get("bindings")
    fields = dict(entity_fields(document))
    if not isinstance(bindings, list) or len(bindings) > len(fields):
        raise InvalidLayout("Die Zuordnung der Entitäten ist ungültig.")
    region_ids = set(fields)
    if any(value[key] for value, key in fields.values()):
        raise InvalidLayout("Entitäts-IDs müssen in den Zuordnungen der Layoutdatei stehen.")
    used = set()
    normalized = []
    for binding in bindings:
        if not isinstance(binding, dict):
            raise InvalidLayout("Ein Platzhalter für eine Entität ist ungültig.")
        regions = binding.get("regions")
        source = binding.get("source", "")
        device_class, unit = binding.get("device_class", ""), binding.get("unit", "")
        label = binding.get("label", "")
        domain = binding.get("domain", "")
        if (not isinstance(regions, list) or not regions or len(regions) > len(region_ids)
                or any(not isinstance(region, str) or region not in region_ids or region in used for region in regions)
                or len(set(regions)) != len(regions)):
            raise InvalidLayout("Eine Entitätszuordnung verweist auf ein ungültiges oder bereits zugeordnetes Element.")
        if (not isinstance(source, str) or len(source) > 255 or (source and not ENTITY_ID.fullmatch(source))
                or not isinstance(device_class, str) or len(device_class) > 64 or not isinstance(unit, str) or len(unit) > 32
                or not isinstance(label, str) or len(label) > 80
                or not isinstance(domain, str) or domain not in ("", "weather", "media_player", "calendar")
                or (domain and source and source.partition(".")[0] != domain)):
            raise InvalidLayout("Ein Entitäts-Platzhalter enthält ungültige Angaben.")
        used.update(regions)
        item = {"regions": list(regions), "source": source if include_entities else "", "device_class": device_class, "unit": unit}
        if domain:
            item["domain"] = domain
        if binding.get("required") is True:
            item["required"] = True
        if binding.get("feature") == "hourly" and domain == "weather":
            item["feature"] = "hourly"
        if label.strip():
            item["label"] = label.strip()
        if binding.get("replace_text") is True:
            item["replace_text"] = True
        normalized.append(item)
    return _file(raw["kind"], document, normalized)


def prepare_file(raw, states):
    file = normalize_file(raw)
    states = {state.entity_id: state for state in states}
    entities = {key: _metadata(state) | {"domain": key.partition(".")[0]} for key, state in states.items()}
    hints = [tuple((field, binding[field]) for field in ("device_class", "unit", "domain") if binding.get(field))
             for binding in file["bindings"]]
    hint_counts = Counter(hints)
    choices = []
    for binding, matching in zip(file["bindings"], hints, strict=True):
        source = binding["source"]
        if source in entities and source_matches(binding, states[source]):
            choices.append(source)
            continue
        if not matching or hint_counts[matching] != 1:
            choices.append("")
            continue
        matches = [key for key, metadata in entities.items() if source_matches(binding, states[key])
                   and all(metadata[field] == value or field == "unit" and convert(1, metadata[field], value) is not None
                           for field, value in matching)]
        choices.append(matches[0] if len(matches) == 1 else "")
    return {"file": file, "choices": choices}


def apply_choices(raw, choices):
    file = normalize_file(raw)
    if not isinstance(choices, list) or len(choices) != len(file["bindings"]):
        raise InvalidLayout("Ordne die Entitäten zuerst im Importdialog zu.")
    entities = {}
    replace_text = set()
    for binding, entity in zip(file["bindings"], choices, strict=True):
        if not isinstance(entity, str) or len(entity) > 255 or (entity and not ENTITY_ID.fullmatch(entity)):
            raise InvalidLayout("Wähle gültige Entitäten oder lass Platzhalter frei.")
        if entity and binding.get("domain") and entity.partition(".")[0] != binding["domain"]:
            raise InvalidLayout("Wähle eine Entität des passenden Typs.")
        if binding.get("required") and not entity:
            raise InvalidLayout("Wähle zuerst die benötigte Entität.")
        entities.update(dict.fromkeys(binding["regions"], entity))
        if entity and binding.get("replace_text"):
            replace_text.update(binding["regions"])
        binding["source"] = entity
    document = normalize_document(file["document"])
    for reference, (fields, key) in entity_fields(document):
        fields[key] = entities.get(reference, "")
        if fields.get("type") == "text" and reference in replace_text:
            fields["text"] = ""
    return file, normalize_document(document)
