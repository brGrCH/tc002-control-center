"""Versioned layout files and entity assignment for portable TC002 designs."""

from collections import Counter

from .model import ENTITY_ID, InvalidLayout, normalize_document, region_rules
from .template_collection import BASIC_TEMPLATES, DESIGNED_TEMPLATES

FORMAT = "tc002-layout"
VERSION = 1
MAX_TEMPLATES = 50


def _file(kind, document, bindings):
    return {"format": FORMAT, "version": VERSION, "kind": kind, "document": document, "bindings": bindings}


_TEMPLATE_DEFINITIONS = DESIGNED_TEMPLATES | BASIC_TEMPLATES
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
        if summary["builtin"] and key in DESIGNED_TEMPLATES:
            design = DESIGNED_TEMPLATES[key]
            text_regions = {region["id"] for region in item["document"]["regions"] if region["type"] == "text"}
            value_count = sum(bool(text_regions.intersection(binding["regions"])) for binding in item["bindings"])
            summary.update(designed=True, description=design["description"], category=design["category"], value_count=value_count)
        elif summary["builtin"]:
            summary.update(description=BASIC_TEMPLATES[key]["description"], category="basics")
        summaries[key] = summary
    return summaries


def _metadata(state):
    attributes = state.attributes if state else {}
    return {"device_class": str(attributes.get("device_class") or "")[:64],
            "unit": str(attributes.get("unit_of_measurement") or "")[:32]}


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


def entity_fields(document):
    """Address both the displayed value and each explicitly bound rule."""
    for region in document["regions"]:
        yield region["id"], region
        for index, rule in enumerate(region_rules(region)):
            if "entity" in rule:
                yield f'{region["id"]}:{index}', rule


def from_document(document, read_state, *, kind, include_entities):
    document = normalize_document(document)
    by_entity = {}
    for reference, fields in entity_fields(document):
        if entity := fields["entity"]:
            binding = by_entity.setdefault(entity, {
                "regions": [], "source": entity if include_entities else "", **_metadata(read_state(entity)),
            })
            binding["regions"].append(reference)
            fields["entity"] = ""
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
    if any(value["entity"] for value in fields.values()):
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
        if (not isinstance(regions, list) or not regions or len(regions) > len(region_ids)
                or any(not isinstance(region, str) or region not in region_ids or region in used for region in regions)
                or len(set(regions)) != len(regions)):
            raise InvalidLayout("Eine Entitätszuordnung verweist auf ein ungültiges oder bereits zugeordnetes Element.")
        if (not isinstance(source, str) or len(source) > 255 or (source and not ENTITY_ID.fullmatch(source))
                or not isinstance(device_class, str) or len(device_class) > 64 or not isinstance(unit, str) or len(unit) > 32
                or not isinstance(label, str) or len(label) > 80):
            raise InvalidLayout("Ein Entitäts-Platzhalter enthält ungültige Angaben.")
        used.update(regions)
        item = {"regions": list(regions), "source": source if include_entities else "", "device_class": device_class, "unit": unit}
        if label.strip():
            item["label"] = label.strip()
        if binding.get("replace_text") is True:
            item["replace_text"] = True
        normalized.append(item)
    return _file(raw["kind"], document, normalized)


def prepare_file(raw, states):
    file = normalize_file(raw)
    entities = {state.entity_id: _metadata(state) for state in states}
    hints = [tuple((field, binding[field]) for field in ("device_class", "unit") if binding[field])
             for binding in file["bindings"]]
    hint_counts = Counter(hints)
    choices = []
    for binding, matching in zip(file["bindings"], hints, strict=True):
        source = binding["source"]
        if source in entities:
            choices.append(source)
            continue
        if not matching or hint_counts[matching] != 1:
            choices.append("")
            continue
        matches = [key for key, metadata in entities.items()
                   if all(metadata[field] == value for field, value in matching)]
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
        entities.update(dict.fromkeys(binding["regions"], entity))
        if entity and binding.get("replace_text"):
            replace_text.update(binding["regions"])
        binding["source"] = entity
    document = normalize_document(file["document"])
    for reference, fields in entity_fields(document):
        fields["entity"] = entities.get(reference, "")
        if fields.get("type") == "text" and reference in replace_text:
            fields["text"] = ""
    return file, normalize_document(document)
