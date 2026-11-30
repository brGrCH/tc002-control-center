"""Validate editor documents and resolve them into AWTRIX NG layouts."""

from collections.abc import Callable
from decimal import Decimal, ROUND_HALF_UP, localcontext
import math
import re
from typing import Any

from .charts import (
    CHART_WINDOWS, background_color, background_gradient_commands, bar_columns, chart_draw_commands, display_colors, gradient_color,
    progress_gradient_commands,
)
from .icon_pixels import ICON_SIZES, animated_icon, effect_frames, gif_data_url, icon_draw_commands, normalize_bitmap
from .measurement_units import convert
from .raster_fonts import RASTER_FONTS, fit_text, raster_text, text_size

WIDTH = 52
HEIGHT = 16
FONT = "matrix-light6"
FONTS = {"small", "large", "matrix-chunky6", "matrix-chunky6x", "matrix-light6", "matrix-light6x",
         "matrix-chunky8", "matrix-chunky8x", "matrix-chunky8x6", "matrix-light8", "matrix-light8x", "matrix-light8x6",
         *RASTER_FONTS}
TEST_SECONDS = 5
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
IDENTIFIER = re.compile(r"[a-zA-Z0-9_-]{1,32}")
ENTITY_ID = re.compile(r"[a-z0-9_]+\.[a-z0-9_]+")
NUMERIC_TEXT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]+))?")
STATE_OPERATORS = {"equals", "not_equals"}
NUMERIC_OPERATORS = {"above", "at_least", "below", "at_most"}
RULE_ACTIONS = {
    "text": {"color", "text", "scroll", "hide", "animation"},
    "bar": {"color", "track", "hide"},
    "chart": {"color", "hide"},
    "line": {"color", "hide"},
    "icon": {"bitmap", "tint", "hide"},
}
MAX_REGION_RULES = 12
UNIT_FORMAT_FIELDS = ("show_unit", "unit_source", "unit_text", "unit_space")
ANIMATION_PERIODS = (1200, 2400, 3600)
GRADIENT_PHASES = (0, 4, 12, 20, 28, 36, 40, 36, 28, 20, 12, 4)
RAINBOW = tuple({"value": index, "color": color} for index, color in enumerate((
    "#FF475E", "#FFDC4B", "#81E954", "#48E2E5", "#587FFF", "#D76BFF", "#FF475E",
)))
RAINBOW_STEPS = 24


class InvalidLayout(ValueError):
    """A user-editable field has an invalid value."""


def _string(value: Any, size: int, label: str) -> str:
    if not isinstance(value, str) or len(value) > size:
        raise InvalidLayout(f"{label} darf höchstens {size} Zeichen enthalten.")
    return value


def _color(value: Any) -> str:
    if not isinstance(value, str) or not COLOR.fullmatch(value):
        raise InvalidLayout("Farben müssen als #RRGGBB angegeben werden.")
    return value.upper()


def _number(value: Any, label: str) -> float:
    if type(value) not in (float, int) or not -1e12 <= value <= 1e12:
        raise InvalidLayout(f"{label} muss eine gültige Zahl sein.")
    return float(value)


def normalize_gradient(raw: Any) -> dict:
    if not isinstance(raw, dict) or type(raw.get("enabled")) is not bool:
        raise InvalidLayout("Wähle einen gültigen Farbverlauf.")
    stops = raw.get("stops")
    if not isinstance(stops, list) or not 2 <= len(stops) <= 3 or any(not isinstance(stop, dict) for stop in stops):
        raise InvalidLayout("Ein Verlauf braucht zwei oder drei Farbstützpunkte.")
    points = sorted(
        ({"value": _number(stop.get("value"), "Der Schwellwert"), "color": _color(stop.get("color"))} for stop in stops),
        key=lambda stop: stop["value"],
    )
    if len({stop["value"] for stop in points}) != len(points):
        raise InvalidLayout("Gib jedem Farbstützpunkt einen anderen Schwellwert.")
    return {"enabled": raw["enabled"], "stops": points}


def _chart_size(size, lower, upper):
    if type(size) is not int or not lower <= size <= upper:
        raise InvalidLayout("Breite und Abstand müssen im angegebenen Pixelbereich liegen.")
    return size


def _background_gradient(raw):
    gradient = normalize_gradient(raw)
    direction = raw.get("direction", "horizontal")
    if direction not in ("horizontal", "vertical"):
        raise InvalidLayout("Wähle einen waagrechten oder senkrechten Hintergrundverlauf.")
    if any(not 0 <= stop["value"] <= 100 for stop in gradient["stops"]):
        raise InvalidLayout("Die Positionen des Hintergrundverlaufs müssen zwischen 0 und 100 % liegen.")
    return gradient | {"direction": direction}


def _active_background(scope):
    gradient = scope.get("background_gradient", {})
    return gradient if gradient.get("enabled") else None


def _animation(raw, *, background=False):
    if not isinstance(raw, dict):
        raise InvalidLayout("Wähle eine gültige Animation.")
    mode = raw.get("mode")
    period = raw.get("period", 2400)
    modes = ("blink", "color", "gradient", "rainbow", "blend") if background else ("blink", "color")
    if mode not in modes or type(period) is not int or period not in ANIMATION_PERIODS:
        raise InvalidLayout("Animation oder Geschwindigkeit ist ungültig.")
    animation = {"mode": mode, "period": period}
    if mode in ("color", "blend"):
        animation["color"] = _color(raw.get("color", "#FFAA42"))
    if mode == "rainbow":
        direction = raw.get("direction", "right")
        if direction not in ("right", "left", "down", "up"):
            raise InvalidLayout("Wähle eine gültige Richtung für den Regenbogen.")
        animation["direction"] = direction
    return animation


def _normalize_background_animation(raw, scope):
    if raw.get("background_animation") is not None:
        animation = _animation(raw["background_animation"], background=True)
        gradient = _active_background(scope)
        if not gradient and not scope.get("background") and animation["mode"] != "rainbow":
            raise InvalidLayout("Wähle zuerst eine Hintergrundfarbe oder einen Verlauf.")
        if animation["mode"] == "gradient" and not gradient:
            raise InvalidLayout("Wähle einen Hintergrundverlauf für diese Bewegung.")
        scope["background_animation"] = animation


def normalize_document(raw: dict, *, allow_pages=True) -> dict:
    """Return an independent document with only supported fields."""
    if not isinstance(raw, dict):
        raise InvalidLayout("Das Layout ist ungültig.")
    name = _string(raw.get("name", ""), 80, "Der App-Name").strip()
    if not name:
        raise InvalidLayout("Gib der App einen Namen.")
    duration = raw.get("duration", 0)
    if type(duration) is not int or not 0 <= duration <= 3600:
        raise InvalidLayout("Die Dauer muss eine ganze Zahl zwischen 0 und 3600 s sein.")
    regions = raw.get("regions")
    if not isinstance(regions, list) or len(regions) > 16:
        raise InvalidLayout("Ein Layout kann bis zu 16 Elemente enthalten.")
    normalized = [_normalize_region(region) for region in regions]
    if len({region["id"] for region in normalized}) != len(normalized):
        raise InvalidLayout("Zwei Elemente haben dieselbe ID.")
    if sum(_can_scroll(region) for region in normalized) > 8:
        raise InvalidLayout("Die Uhr erlaubt bis zu acht Lauftexte pro App.")
    if sum(region["type"] == "icon" for region in normalized) > 4:
        raise InvalidLayout("Die Uhr erlaubt bis zu vier Icons pro App.")
    document = {"name": name, "duration": duration, "background": _color(raw.get("background", "#000000")),
                "regions": normalized}
    if "background_gradient" in raw:
        document["background_gradient"] = _background_gradient(raw["background_gradient"])
    _normalize_background_animation(raw, document)
    overlay = raw.get("weather_effect", "")
    if overlay:
        if overlay not in ("rain", "snow", "thunder", "auto"):
            raise InvalidLayout("Wähle einen gültigen Wettereffekt.")
        entity = _string(raw.get("weather_entity", ""), 255, "Die Wetterentität")
        if entity and (not ENTITY_ID.fullmatch(entity) or not entity.startswith("weather.")):
            raise InvalidLayout("Wähle eine Wetterentität für den Wettereffekt.")
        document.update(weather_effect=overlay, weather_entity=entity)
    app_background_layer = bool(_active_background(document) or document.get("background_animation"))
    if len(normalized) + app_background_layer + sum(_needs_background_layer(region) for region in normalized) > 16:
        raise InvalidLayout("Die Uhr erlaubt bis zu 16 Bereiche. Einige Hintergründe belegen einen zusätzlichen Bereich.")
    assets = bool(document.get("background_animation")) + sum(
        _uses_image(region) + bool(region.get("background_animation")) for region in normalized)
    if assets > 4:
        raise InvalidLayout("Die Uhr erlaubt bis zu vier animierte Bereiche pro Layout.")
    if allow_pages:
        if palette := _string(raw.get("palette", ""), 40, "Der Farbstil").strip():
            document["palette"] = palette
        hide_zero = _string(raw.get("hide_when_zero", ""), 255, "Die Entitäts-ID")
        if "hide_when_zero" in raw:
            if hide_zero and not ENTITY_ID.fullmatch(hide_zero):
                raise InvalidLayout("Wähle eine gültige Entität für die Sichtbarkeitsregel.")
            document["hide_when_zero"] = hide_zero
        pages = raw.get("pages", [])
        if not isinstance(pages, list) or len(pages) > 7:
            raise InvalidLayout("Eine App kann bis zu acht Seiten enthalten.")
        if pages:
            interval = raw.get("page_interval", 5)
            if type(interval) is not int or not 1 <= interval <= 120:
                raise InvalidLayout("Das Wechselintervall muss zwischen 1 und 120 Sekunden liegen.")
            document["page_interval"] = interval
            document["pages"] = []
            for index, page in enumerate(pages, start=2):
                if not isinstance(page, dict):
                    raise InvalidLayout("Die App-Seite ist ungültig.")
                page_name = _string(page.get("name", f"Seite {index}"), 80, "Der Seitenname").strip()
                document["pages"].append(normalize_document(
                    page | {"name": page_name or f"Seite {index}", "duration": 0}, allow_pages=False,
                ))
        if raw.get("duration_when") is not None:
            rule = raw["duration_when"]
            comparison = normalize_comparison(rule)
            entity = _string(rule.get("entity", ""), 255, "Die Regel-Entität")
            seconds = rule.get("seconds")
            if (entity and not ENTITY_ID.fullmatch(entity)) or type(seconds) is not int or not 1 <= seconds <= 3600:
                raise InvalidLayout("Wähle eine gültige Entität und Dauer für die Dauerregel.")
            document["duration_when"] = comparison | {"entity": entity, "seconds": seconds}
    return document


def normalize_palettes(raw):
    if not isinstance(raw, dict) or len(raw) > 24:
        raise InvalidLayout("Speichere bis zu 24 Farbstile.")
    palettes = {}
    for name, colors in raw.items():
        if not isinstance(name, str) or name != name.strip() or not 1 <= len(name) <= 40:
            raise InvalidLayout("Gib dem Farbstil einen Namen mit bis zu 40 Zeichen.")
        if not isinstance(colors, dict) or colors.keys() != {"background", "foreground", "accent"}:
            raise InvalidLayout("Wähle drei Farben für den Farbstil.")
        palettes[name] = {key: _color(value) for key, value in colors.items()}
    return palettes


def apply_palette(document, palette):
    if not palette:
        return document
    return document | {"background": palette["background"], "regions": [
        region | {"color": palette["foreground" if region["type"] in ("text", "line") else "accent"]}
        if region["type"] != "icon" else region for region in document["regions"]
    ]}


def _needs_background_layer(region: dict) -> bool:
    if region["type"] == "line":
        return False
    if region.get("background_animation"):
        return True
    if "background" not in region and not _active_background(region):
        return False
    if region["type"] == "text":
        return region["font"] not in RASTER_FONTS or _uses_image(region)
    return _uses_image(region)


def _uses_image(region):
    return bool(region.get("animation") or any(rule["effects"].get("animation") for rule in region_rules(region)) or
                (region["type"] == "icon" and (
        "frames" in region["bitmap"] or any(
            "frames" in rule["effects"].get("bitmap", {}) for rule in region_rules(region)))))


def _can_scroll(region: dict) -> bool:
    if region["type"] != "text" or region["font"] in RASTER_FONTS:
        return False
    effects = [rule["effects"] for rule in region_rules(region)]
    can_use_native = not region.get("animation") or any("animation" in e and e["animation"] is None for e in effects)
    return can_use_native and (region["scroll"] or any(e.get("scroll") for e in effects))


def region_rules(region: dict) -> list:
    """Read current and legacy stored layouts without forcing a device write."""
    if "rules" in region:
        return region["rules"]
    if rule := region.get("rule"):
        return [dict(operator=rule["operator"], threshold=rule["threshold"],
                     effects={rule["action"]: rule.get("value", True)})]
    return []


def _bitmap(value: Any) -> dict:
    try:
        return normalize_bitmap(value)
    except ValueError as err:
        raise InvalidLayout(str(err)) from err


def _rule_number(value: str) -> float | None:
    if not NUMERIC_TEXT.fullmatch(value):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def normalize_comparison(raw: Any) -> dict:
    """Validate a comparison shared by element rules and app visibility."""
    if not isinstance(raw, dict):
        raise InvalidLayout("Die Bedingung ist ungültig.")
    operator = raw.get("operator")
    if not isinstance(operator, str) or operator not in STATE_OPERATORS | NUMERIC_OPERATORS:
        raise InvalidLayout("Wähle einen Vergleich für die Bedingung.")
    threshold = _string(raw.get("threshold"), 120, "Der Vergleichswert").strip()
    if not threshold or (operator in NUMERIC_OPERATORS and _rule_number(threshold) is None):
        raise InvalidLayout("Gib einen gültigen Vergleichswert für die Bedingung ein.")
    return {"operator": operator, "threshold": threshold}


def _normalize_rule(raw: Any, kind: str) -> dict:
    rule = normalize_comparison(raw) | {"effects": {}}
    effects = raw.get("effects")
    if not isinstance(effects, dict) or not effects or effects.keys() - RULE_ACTIONS[kind]:
        raise InvalidLayout("Wähle eine Änderung für diesen Elementtyp.")
    if "entity" in raw:
        entity = _string(raw["entity"], 255, "Die Regel-Entität")
        if entity and not ENTITY_ID.fullmatch(entity):
            raise InvalidLayout("Wähle eine gültige Home-Assistant-Entität für die Regel.")
        rule["entity"] = entity
    for action, value in effects.items():
        if action in ("color", "track") or (action == "tint" and value is not None):
            value = _color(value)
        elif action == "text":
            value = _string(value, 120, "Der Ersatztext")
        elif action in ("scroll", "hide") and type(value) is not bool:
            raise InvalidLayout("Wähle eine gültige Ein/Aus-Einstellung für diese Regel.")
        elif action == "bitmap":
            value = _bitmap(value)
        elif action == "animation" and value is not None:
            value = _animation(value)
        rule["effects"][action] = value
    return rule


def compare_condition(rule: dict, reading: tuple[str, str] | None) -> bool | None:
    """Return None when an entity does not provide a comparable state."""
    if not reading or reading[0] in ("unknown", "unavailable", ""):
        return None
    state = reading[0]
    operator, threshold = rule["operator"], rule["threshold"]
    if operator == "equals":
        return state == threshold
    if operator == "not_equals":
        return state != threshold
    number = _rule_number(state.strip())
    if number is None:
        return None
    limit = float(threshold)
    if operator == "above":
        return number > limit
    if operator == "at_least":
        return number >= limit
    if operator == "below":
        return number < limit
    return number <= limit


def _normalize_region(raw: Any) -> dict:
    if not isinstance(raw, dict):
        raise InvalidLayout("Ein Element ist ungültig.")
    region_id = raw.get("id", "")
    if not isinstance(region_id, str) or not IDENTIFIER.fullmatch(region_id):
        raise InvalidLayout("Die Element-ID ist ungültig.")
    box = raw.get("box")
    if not isinstance(box, list) or len(box) != 4 or any(type(n) is not int for n in box):
        raise InvalidLayout("Position und Grösse müssen ganze Pixel sein.")
    x, y, width, height = box
    if x < 0 or y < 0 or width < 1 or height < 1 or x + width > WIDTH or y + height > HEIGHT:
        raise InvalidLayout("Jedes Element muss vollständig auf dem Raster liegen.")
    entity_id = _string(raw.get("entity", ""), 255, "Die Entitäts-ID")
    if entity_id and not ENTITY_ID.fullmatch(entity_id):
        raise InvalidLayout("Wähle eine gültige Home-Assistant-Entität.")
    kind = raw.get("type")
    if not isinstance(kind, str) or kind not in RULE_ACTIONS:
        raise InvalidLayout("Dieser Elementtyp wird noch nicht unterstützt.")
    region = {"id": region_id, "box": list(box), "type": kind, "entity": entity_id,
              "color": _color(raw.get("color", "#FFFFFF"))}
    if raw.get("background") is not None:
        region["background"] = _color(raw["background"])
    if "background_gradient" in raw:
        region["background_gradient"] = _background_gradient(raw["background_gradient"])
    try:
        rules = region_rules(raw)
    except (KeyError, TypeError, AttributeError) as err:
        raise InvalidLayout("Die Regel des Elements ist ungültig.") from err
    if not isinstance(rules, list) or len(rules) > MAX_REGION_RULES:
        raise InvalidLayout(f"Ein Element kann bis zu {MAX_REGION_RULES} Regeln enthalten.")
    if rules:
        region["rules"] = [_normalize_rule(rule, kind) for rule in rules]
    _normalize_background_animation(raw, region)
    if raw.get("animation") is not None:
        if kind not in ("text", "icon"):
            raise InvalidLayout("Elementanimationen stehen für Text und Icons zur Verfügung.")
        region["animation"] = _animation(raw["animation"])
    if kind == "line":
        return region
    if kind in ("text", "bar"):
        if attribute := _string(raw.get("attribute", ""), 120, "Das Entitätsattribut"):
            region["attribute"] = attribute
        if summary := raw.get("summary"):
            if summary not in ("trend", "daily_min", "daily_max"):
                raise InvalidLayout("Wähle eine gültige Auswertung.")
            region["summary"] = summary
    if kind in ("text", "bar", "chart"):
        if raw.get("unit_auto") is True:
            region["unit_auto"] = True
        for field in ("scale_unit", "display_unit") if kind == "text" else ("scale_unit",):
            if target := raw.get(field):
                if not isinstance(target, str) or target not in ("W", "kW", "Wh", "kWh", "°C", "°F", "K"):
                    raise InvalidLayout("Wähle eine gültige Masseinheit.")
                region[field] = target
        if "secondary_entity" in raw:
            second = _string(raw["secondary_entity"], 255, "Die zweite Entitäts-ID")
            if second and not ENTITY_ID.fullmatch(second):
                raise InvalidLayout("Wähle eine gültige zweite Entität.")
            region["secondary_entity"] = second
        if kind != "chart" and (operation := raw.get("operation")):
            if operation not in ("add", "subtract", "multiply", "divide"):
                raise InvalidLayout("Wähle eine gültige Berechnung.")
            region["operation"] = operation
        if kind == "chart" and "secondary_color" in raw:
            region["secondary_color"] = _color(raw["secondary_color"])
    if kind in ("text", "bar", "chart") and "gradient" in raw:
        region["gradient"] = normalize_gradient(raw["gradient"])
    if kind == "text":
        font = raw.get("font", FONT)
        align = raw.get("align", "center")
        decimals = raw.get("decimals")
        if not isinstance(font, str) or font not in FONTS or align not in ("start", "center", "end"):
            raise InvalidLayout("Schrift oder Ausrichtung ist ungültig.")
        if decimals is not None and (type(decimals) is not int or not 0 <= decimals <= 6):
            raise InvalidLayout("Wähle zwischen 0 und 6 Dezimalstellen oder Automatisch.")
        unit_source = raw.get("unit_source", "entity")
        unit_space = raw.get("unit_space", True)
        if unit_source not in ("entity", "custom") or type(unit_space) is not bool:
            raise InvalidLayout("Wähle eine gültige Einheit und Leerzeichen-Einstellung.")
        unit_text = _string(raw.get("unit_text", ""), 24, "Die eigene Einheit").strip()
        if mode := raw.get("scroll_mode"):
            if mode not in ("loop", "bounce", "wrap"):
                raise InvalidLayout("Wähle eine gültige Lauftext-Bewegung.")
            region["scroll_mode"] = mode
        for field, lower, upper in (("scroll_speed", 1, 500), ("scroll_hold", 0, 10000)):
            if field in raw:
                value = raw[field]
                if type(value) is not int or not lower <= value <= upper:
                    raise InvalidLayout("Lauftext-Geschwindigkeit oder Pause liegt ausserhalb des gültigen Bereichs.")
                region[field] = value
        return region | {
            "font": font, "align": align, "scroll": raw.get("scroll", True) is True,
            "show_unit": raw.get("show_unit", True) is True,
            "decimals": decimals,
            "text": _string(raw.get("text", ""), 120, "Text und Präfix"),
            **({"fit_text": True} if raw.get("fit_text") is True else {}),
            **({"unit_source": "custom"} if unit_source == "custom" else {}),
            **({"unit_text": unit_text} if unit_text else {}),
            **({"unit_space": False} if not unit_space else {}),
            **({"show_sign": True} if raw.get("show_sign") is True else {}),
        }
    if kind == "bar":
        minimum = _number(raw.get("min", 0), "Minimum")
        maximum = _number(raw.get("max", 100), "Maximum")
        if maximum <= minimum:
            raise InvalidLayout("Das Maximum muss grösser als das Minimum sein.")
        bar = region | {"min": minimum, "max": maximum, "track": _color(raw.get("track", "#202020"))}
        if "fixed" in raw:
            fixed = raw["fixed"]
            if type(fixed) is not int or not 0 <= fixed <= 100:
                raise InvalidLayout("Der feste Balkenwert muss zwischen 0 und 100 % liegen.")
            bar["fixed"] = fixed
        return bar
    if kind == "chart":
        chart_type, scale, window = raw.get("chart_type", "line"), raw.get("scale", "auto"), raw.get("window", 360)
        if chart_type not in ("line", "bar") or scale not in ("auto", "fixed") or type(window) is not int or window not in CHART_WINDOWS:
            raise InvalidLayout("Wähle Diagrammtyp, Zeitraum und Skalierung.")
        chart = region | {"chart_type": chart_type, "window": window, "scale": scale}
        for field, lower, upper in (("line_width", 1, 5), ("bar_width", 1, 16), ("bar_gap", 0, 16)):
            if field in raw:
                chart[field] = _chart_size(raw[field], lower, upper)
        if scale == "fixed":
            minimum, maximum = _number(raw.get("min"), "Minimum"), _number(raw.get("max"), "Maximum")
            if maximum <= minimum:
                raise InvalidLayout("Das Maximum muss grösser als das Minimum sein.")
            chart.update(min=minimum, max=maximum)
        return chart
    tint = raw.get("tint")
    size = raw.get("icon_size", 0)
    if type(size) is not int or size not in (0, *ICON_SIZES):
        raise InvalidLayout("Wähle Einpassen oder eine feste Icon-Grösse von 6, 8 oder 12 px.")
    if size:
        region["icon_size"] = size
    for field in ("align", "valign"):
        alignment = raw.get(field, "center")
        if alignment not in ("start", "center", "end"):
            raise InvalidLayout("Die horizontale oder vertikale Ausrichtung des Icons ist ungültig.")
        if alignment != "center":
            region[field] = alignment
    return region | {"bitmap": _bitmap(raw.get("bitmap")), "tint": _color(tint) if tint is not None else None}


def entity_ids(document: dict) -> set[str]:
    """Return the Home Assistant entities used by a saved layout."""
    entities = {entity for region in document["regions"]
                for entity in (region["entity"], region.get("secondary_entity"), *(rule.get("entity") for rule in region_rules(region))) if entity}
    for page in document.get("pages", []):
        entities.update(entity_ids(page))
    if (rule := document.get("duration_when")) and rule["entity"]:
        entities.add(rule["entity"])
    if document.get("hide_when_zero"):
        entities.add(document["hide_when_zero"])
    if document.get("weather_entity"):
        entities.add(document["weather_entity"])
    return entities


def _region_reading(region, reading, read_entity, read_attribute, series):
    if region.get("attribute"):
        reading = read_attribute(region["entity"], region["attribute"]) if read_attribute else None
    if not reading:
        return None
    state, unit = reading
    value = _rule_number(state)
    if operation := region.get("operation"):
        other = read_entity(region["secondary_entity"]) if region.get("secondary_entity") else None
        other_value = _rule_number(other[0]) if other else None
        if value is None or other_value is None or (operation == "divide" and other_value == 0):
            return None
        if operation in ("add", "subtract"):
            other_value = convert(other_value, other[1], unit)
            if other_value is None:
                return None
        if operation == "add":
            value += other_value
        elif operation == "subtract":
            value -= other_value
        elif operation == "multiply":
            value *= other_value
            unit = ""
        else:
            value /= other_value
            unit = ""
        state = f"{value:.12g}"
    if (summary := region.get("summary")) and not region.get("attribute"):
        details = series.get((region["entity"], 60 if summary == "trend" else 0), {})
        if summary == "trend":
            previous = next((value for value in details.get("values", [])[:-1] if value is not None), None)
            return ("^" if value > previous else "v" if value < previous else "=", "") if value is not None and previous is not None else None
        extremum = details.get("min" if summary == "daily_min" else "max")
        if extremum is None and value is None:
            return None
        if value is None:
            value = extremum
        elif extremum is not None:
            value = min(value, extremum) if summary == "daily_min" else max(value, extremum)
        state = f"{value:.12g}"
    return state, unit


_AUTO_UNITS = {"W": ("W", 1), "kW": ("W", 1000),
               "Wh": ("Wh", 1), "kWh": ("Wh", 1000)}


def _scale_factor(region, reading):
    """Express power and energy scales in W and Wh when auto units are enabled."""
    if not region.get("unit_auto") or not reading:
        return 1
    return _AUTO_UNITS.get(reading[1], ("", 1))[1]


def _display_reading(region, reading):
    state, unit = reading
    if target := region.get("display_unit"):
        value = _rule_number(state)
        scaled = convert(value, unit, target) if value is not None else None
        return (f"{scaled:.12g}", target) if scaled is not None else ("—", "")
    if region.get("unit_auto") and unit in _AUTO_UNITS and (value := _rule_number(state)) is not None:
        base, factor = _AUTO_UNITS[unit]
        value *= factor
        state, unit = (f"{value / 1000:.12g}", "k" + base) if abs(value) >= 1000 else (f"{value:.12g}", base)
    return state, unit


def _scale_value(region, reading, value):
    if not reading or value is None:
        return None
    if target := region.get("scale_unit"):
        return convert(value, reading[1], target)
    return value * _scale_factor(region, reading)


def _reading_text(region, state, unit, decimals):
    value = format_entity_number(state, decimals)[:240]
    if (region.get("fit_text") and (region.get("unit_auto") or region.get("display_unit")) and "." in value
            and NUMERIC_TEXT.fullmatch(value) and "e" not in value.lower()):
        value = value.rstrip("0").rstrip(".")
    if region.get("show_sign") and not value.startswith("+") and (number := _rule_number(value)) is not None and number > 0:
        value = "+" + value
    if region.get("unit_source") == "custom":
        unit = region.get("unit_text", "")
    if region["show_unit"] and unit:
        separator = " " if value and region.get("unit_space", True) else ""
        value += separator + unit[:24]
    return " ".join(part for part in (region["text"], value) if part)


def _split_reading(region, current, width, height):
    if width < 32 or height < 14 or region["text"] or not region["show_unit"]:
        return []
    state, measured_unit = current
    unit = region.get("unit_text", "") if region.get("unit_source") == "custom" else measured_unit[:24]
    if not unit or text_size(unit, "small")[0] > width:
        return []
    value = _reading_text(region | {"show_unit": False}, state, "", region["decimals"])
    fitted, font = fit_text(value, region["font"], width, height - 7)
    if value != fitted:
        return []
    primary = raster_text(value, font, region["align"], width, height - 7)
    suffix = raster_text(unit, "small", region["align"], width, 6)
    suffix[1::2] = [row + height - 6 for row in suffix[1::2]]
    return primary + suffix


def _weather_overlay(document, read_entity):
    effect = document.get("weather_effect")
    if entity := document.get("weather_entity"):
        reading = read_entity(entity)
        state = reading[0] if reading else ""
        active = {"rainy": "rain", "pouring": "rain", "hail": "rain", "snowy": "snow",
                  "snowy-rainy": "snow", "lightning": "thunder", "lightning-rainy": "thunder"}.get(state)
        return active if effect == "auto" or active == effect else None
    return effect if effect != "auto" else None


def _animation_image(width, height, frames):
    image = gif_data_url(width, height, frames)
    if len(image) > 8192:
        raise InvalidLayout("Ein animierter Bereich ist für die Uhr zu gross. Verkleinere das Element.")
    return image


def _background_image(scope, width, height, display):
    animation = scope["background_animation"]
    mode = animation["mode"]
    gradient = _active_background(scope)
    direction = animation.get("direction") if mode == "rainbow" else (gradient or {}).get("direction")
    vertical = direction in ("vertical", "down", "up")
    length = height if vertical else width
    steps = min(length, RAINBOW_STEPS)
    cycles = len(GRADIENT_PHASES) if mode in ("gradient", "rainbow", "blend") else 2
    delay = animation["period"] // cycles
    frames = []
    for frame in range(cycles):
        if frame == 1 and mode in ("blink", "color"):
            color = None if mode == "blink" else int(background_color(animation["color"], display)[1:], 16)
            frames.append(([color] * (width * height), delay))
            continue
        band = []
        for offset in range(steps):
            if mode == "rainbow":
                shift = -2 * frame if direction in ("right", "down") else 2 * frame
                position = (offset * RAINBOW_STEPS // steps + shift) % RAINBOW_STEPS
                color = gradient_color(RAINBOW, position / 4)
            elif gradient:
                position = offset * 100 / max(1, steps - 1)
                if mode == "gradient":
                    position += GRADIENT_PHASES[frame]
                color = gradient_color(gradient["stops"], min(position, 200 - position))
            else:
                color = scope["background"]
            if mode == "blend":
                ratio = min(frame, cycles - frame) / (cycles // 2)
                color = gradient_color(({"value": 0, "color": color}, {"value": 1, "color": animation["color"]}), ratio)
            band.append(int(background_color(color, display)[1:], 16))
        expanded = [band[offset * (steps - 1) // max(1, length - 1)] for offset in range(length)]
        pixels = [color for color in expanded for _ in range(width)] if vertical else expanded * height
        frames.append((pixels, delay))
    return _animation_image(width, height, frames)


def build_payload(document: dict, read_entity: Callable[[str], tuple[str, str] | None],
                  *, series=None, test: bool = False, display_settings=None, read_attribute=None) -> dict:
    """Build a native pixel layout from a validated document and current entity values."""
    if not document["regions"]:
        raise InvalidLayout("Füge vor dem Test oder Veröffentlichen ein Element hinzu.")
    regions = []
    readings = {}
    display = display_colors(display_settings or {})
    canvas_color = background_color(document["background"], display)
    used_ids = {region["id"] for region in document["regions"]}
    background_ids = (f"tc002-bg-{index}" for index in range(32) if f"tc002-bg-{index}" not in used_ids)
    if document.get("background_animation"):
        regions.append({"id": next(background_ids), "box": [0, 0, WIDTH, HEIGHT],
                        "icon": _background_image(document, WIDTH, HEIGHT, display)})
        canvas_color = "#000000"
    elif app_gradient := _active_background(document):
        regions.append({"id": next(background_ids), "box": [0, 0, WIDTH, HEIGHT],
                        "draw": background_gradient_commands(WIDTH, HEIGHT, app_gradient, display)})

    def reading_for(entity):
        if not entity:
            return None
        if entity not in readings:
            readings[entity] = read_entity(entity)
        return readings[entity]

    for region in document["regions"]:
        reading = _region_reading(region, reading_for(region["entity"]), reading_for, read_attribute, series or {})
        effects = {}
        for rule in region_rules(region):
            if compare_condition(rule, reading_for(rule.get("entity", region["entity"]))):
                for action, value in rule["effects"].items():
                    effects.setdefault(action, value)
        if effects.get("hide"):
            continue
        region = region | effects
        gradient = region.get("gradient", {})
        stops = gradient["stops"] if gradient.get("enabled") and "color" not in effects else None
        if "text" in effects:
            region["entity"] = ""
        item = {"id": region["id"], "box": region["box"], "color": region["color"]}
        background = background_color(region["background"], display) if region.get("background") else None
        background_gradient = _active_background(region)
        animated_background = region.get("background_animation")
        animation = region.get("animation")
        box = region["box"]
        width, height = box[2:]
        content = {}
        if region["type"] == "text":
            if stops and reading and (level := _scale_value(region, reading, _rule_number(reading[0]))) is not None:
                item["color"] = gradient_color(stops, level)
            value = region["text"]
            current = None
            if region["entity"]:
                if reading is None or reading[0] in ("unknown", "unavailable", ""):
                    value = "—"
                else:
                    current = _display_reading(region, reading)
                    value = _reading_text(region, *current, region["decimals"])
            preferred_font = region["font"]
            font = preferred_font
            stacked = []
            if region.get("fit_text"):
                scroll_text = region["scroll"] and not animation
                fitted, font = fit_text(value, preferred_font, width, height, scroll=scroll_text)
                if fitted != value and current and NUMERIC_TEXT.fullmatch(current[0].strip()):
                    if not animation and not scroll_text:
                        stacked = _split_reading(region, current, width, height)
                    if not stacked:
                        for precision in range((region["decimals"] if region["decimals"] is not None else 7) - 1, -1, -1):
                            candidate = _reading_text(region, *current, precision)
                            adjusted, candidate_font = fit_text(candidate, preferred_font, width, height)
                            if adjusted == candidate:
                                fitted, font = adjusted, candidate_font
                                break
                        else:
                            # A clipped number can be mistaken for a valid reading.
                            fitted, font = fit_text("—", preferred_font, width, height)
                value = fitted
            if stacked:
                content = {"draw": [["pixels", item["color"], *stacked]]}
            elif animation:
                pixels = raster_text(value, font, region["align"], width, height)
                if pixels:
                    mask = [None] * (width * height)
                    color = int(item["color"][1:], 16)
                    for x, y in zip(pixels[::2], pixels[1::2], strict=True):
                        mask[y * width + x] = color
                    content = {"icon": _animation_image(width, height, effect_frames(mask, animation))}
            elif preferred_font in RASTER_FONTS:
                pixels = raster_text(value, font, region["align"], width, height)
                if pixels:
                    content = {"draw": [["pixels", item["color"], *pixels]]}
            else:
                scroll = region.get("scroll_mode", "loop") if region["scroll"] else "static"
                if region["scroll"] and ("scroll_speed" in region or "scroll_hold" in region):
                    scroll = {"mode": scroll}
                    if "scroll_speed" in region:
                        scroll["speed"] = region["scroll_speed"]
                    if "scroll_hold" in region:
                        scroll["holdMs"] = region["scroll_hold"]
                content = {"text": value, "font": font, "align": region["align"],
                           "scroll": scroll, "textCase": "asTyped"}
        elif region["type"] == "icon":
            bitmap = region["bitmap"]
            icon_options = {"tint": region.get("tint"), "size": region.get("icon_size", 0),
                            "align": region.get("align", "center"), "valign": region.get("valign", "center")}
            if animation or bitmap.get("frames"):
                icon_box, url = animated_icon(bitmap, box, animation=animation, **icon_options)
                if len(url) > 8192:
                    raise InvalidLayout("Das animierte Icon ist für die Uhr zu gross. Verkleinere das Element.")
                content = {"box": icon_box, "icon": url}
            elif draw := icon_draw_commands(bitmap, width, height, **icon_options):
                content = {"draw": draw}
        elif region["type"] == "chart":
            history = (series or {}).get((region["entity"], region["window"]), {})
            if region["chart_type"] == "bar":
                history = (series or {}).get((region["entity"], region["window"], bar_columns(region)), history)
            values = history.get("values", [])
            second = (series or {}).get((region.get("secondary_entity"), region["window"]), {}).get("values", [])
            values = [_scale_value(region, reading, value) if reading else value for value in values]
            if second and (other_reading := reading_for(region["secondary_entity"])):
                second = [_scale_value(region, other_reading, value) for value in second]
            chart = region
            combined = [value for value in (*values, *second) if value is not None] if second else []
            if combined and region["scale"] == "auto":
                low, high = min(combined), max(combined)
                chart = region | {"scale": "fixed", "min": low, "max": high}
            draw = chart_draw_commands(chart, values, stops, gamma=display["gamma"])
            if second:
                draw.extend(chart_draw_commands(chart | {
                    "color": chart.get("secondary_color", "#FFAE55"), "chart_type": "line",
                }, second, None, gamma=display["gamma"]))
            if draw:
                content = {"draw": draw}
        elif region["type"] == "line":
            if not (background or background_gradient or animated_background):
                content = {"draw": [["rectFill", 0, 0, width, height, region["color"]]]}
        else:
            level = _scale_value(region, reading, _rule_number(reading[0])) if reading else None
            scaled = (str(level), "") if level is not None else None
            percent = progress_percent(scaled, region["min"], region["max"]) if region["entity"] else region.get("fixed")
            if percent is not None:
                track = effects.get("track", background or region["track"])
                if "track" in effects:
                    background_gradient = None
                    animated_background = None
                if stops:
                    content = {"draw": progress_gradient_commands(region | {"track": track}, percent, stops,
                                                                  draw_track=not (background_gradient or animated_background))}
                elif background_gradient or animated_background:
                    filled = width * percent // 100
                    content = {"draw": [["rectFill", 0, 0, filled, height, region["color"]]] if filled else []}
                else:
                    content = {"progress": percent, "trackColor": track}
        fill = []
        if animated_background:
            regions.append({"id": next(background_ids), "box": box, "icon": _background_image(region, width, height, display)})
        elif background_gradient:
            fill = background_gradient_commands(width, height, background_gradient, display)
        elif background and (region["type"] != "bar" or not content):
            fill = [["rectFill", 0, 0, width, height, background]]
        if fill:
            if "text" in content or "icon" in content:
                regions.append({"id": next(background_ids), "box": box, "draw": fill})
            else:
                content = {"draw": [*fill, *content.get("draw", [])]}
        if content:
            if region["type"] in ("icon", "chart") or "icon" in content:
                item.pop("color")
            regions.append(item | content)
    if not regions:
        regions.append({"id": "blank", "box": [0, 0, 1, 1], "draw": [["pixel", 0, 0, canvas_color]]})
    payload = {"layout": {"version": 1, "backgroundColor": canvas_color, "regions": regions}}
    if overlay := _weather_overlay(document, reading_for):
        payload["layout"]["overlay"] = overlay
    if test:
        return payload | {"durationMs": TEST_SECONDS * 1000, "wakeup": True, "stack": True}
    if document["duration"]:
        payload["durationMs"] = document["duration"] * 1000
    return payload


def format_entity_number(value: str, decimals: int | None) -> str:
    """Format a decimal HA state with the same rounding as the editor."""
    if decimals is None or len(value) > 240:
        return value
    raw = value.strip()
    match = NUMERIC_TEXT.fullmatch(raw)
    if not match or abs(int(match[1] or '0')) > 300:
        return value
    with localcontext() as context:
        context.prec = 560
        rounded = Decimal(raw).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), f'.{decimals}f')


def progress_percent(reading: tuple[str, str] | None, minimum: float, maximum: float) -> int | None:
    """Scale a finite reading to the firmware's integer percentage."""
    if not reading:
        return None
    try:
        value = float(reading[0])
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    value = max(minimum, min(maximum, value))
    return math.floor(100 * (value - minimum) / (maximum - minimum) + 0.5)
