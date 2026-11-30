"""Localize integration-owned presentation without modifying saved user content."""

from copy import deepcopy
import re

from .messages import ENGLISH

_TOKEN = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _pattern(message):
    parts = _TOKEN.split(message)
    return re.compile("".join(re.escape(part) if index % 2 == 0 else f"(?P<{part}>.+?)"
                              for index, part in enumerate(parts)), re.DOTALL)


_PATTERNS = [(_pattern(message), translation) for message, translation in ENGLISH.items() if _TOKEN.search(message)]


def language_code(language):
    """Use German for every German locale and English otherwise."""
    return "de" if re.match(r"^de(?:[-_]|$)", language or "", re.IGNORECASE) else "en"


def localize(message, language):
    if language_code(language) == "de" or not isinstance(message, str):
        return message
    if message in ENGLISH:
        return ENGLISH[message]
    if dynamic := next(((match, translation) for pattern, translation in _PATTERNS
                        if (match := pattern.fullmatch(message))), None):
        match, translation = dynamic
        fields = match.groupdict()
        if "label" in fields:
            fields["label"] = ENGLISH.get(fields["label"], fields["label"])
        return translation.format_map(fields)
    return message


def _translate_fields(data, fields):
    return data | {field: localize(data[field], "en") for field in fields if field in data}


def _translate_document(document):
    document["name"] = localize(document["name"], "en")
    for region in document["regions"]:
        if "text" in region:
            region["text"] = localize(region["text"], "en")
        if "bitmap" in region:
            region["bitmap"]["name"] = localize(region["bitmap"]["name"], "en")
        for rule in region.get("rules", []):
            effects = rule["effects"]
            if "text" in effects:
                effects["text"] = localize(effects["text"], "en")
            if "bitmap" in effects:
                effects["bitmap"]["name"] = localize(effects["bitmap"]["name"], "en")
    for page in document.get("pages", []):
        _translate_document(page)


def _translate_examples(examples):
    result = deepcopy(examples)
    for example in result:
        attributes = example.get("attributes", {})
        if "media_title" in attributes:
            attributes["media_title"] = localize(attributes["media_title"], "en")
        if title := example.get("feeds", {}).get("tc002_calendar_summary"):
            title["value"] = localize(title["value"], "en")
    return result


def _layout(file):
    result = deepcopy(file)
    _translate_document(result["document"])
    if "bindings" in result:
        result["bindings"] = [_translate_fields(binding, ("label",)) for binding in result["bindings"]]
    if "examples" in result:
        result["examples"] = _translate_examples(result["examples"])
    return result


def localize_panel_result(result, action, language, *, builtin_template=False, builtin_keys=()):
    """Translate response labels, shared built-in layouts and diagnostic messages."""
    if language_code(language) == "de":
        return result
    if action == "warning_sounds":
        return [_translate_fields(sound, ("label", "type")) if sound["type"] == "Signalton" or sound["name"] == "tc002:speech"
                else _translate_fields(sound, ("type",)) for sound in result]
    if action == "layout_thumbnails":
        return {key: _layout(item) if key in builtin_keys else item for key, item in result.items()}
    if action == "layout_prepare" and builtin_template:
        return result | {"file": _layout(result["file"]),
                         **({"examples": _translate_examples(result["examples"])} if "examples" in result else {})}
    if action == "layout_export" and builtin_template:
        return _layout(result)
    if action == "native_prepare":
        return result | {"notes": [localize(note, "en") for note in result["notes"]]}
    if not isinstance(result, dict) or "apps_version" not in result:
        return result
    diagnostic = result["diagnostics"]
    return result | {
        "templates": {key: _translate_fields(item, ("name", "description")) if item.get("builtin") else item
                      for key, item in result["templates"].items()},
        "color_palette": {group: [_translate_fields(color, ("name",)) for color in colors]
                          for group, colors in result["color_palette"].items()},
        "diagnostics": diagnostic | {
            "history": [_translate_fields(event, ("detail",)) for event in diagnostic["history"]],
            "last_rejection": _translate_fields(diagnostic["last_rejection"], ("detail",)) if diagnostic["last_rejection"] else None,
        },
        "controls": result["controls"] | {
            "recent": [_translate_fields(event, ("error",)) for event in result["controls"]["recent"]],
        },
        "error": _translate_fields(result["error"], ("message",)) if result.get("error") else None,
    }
