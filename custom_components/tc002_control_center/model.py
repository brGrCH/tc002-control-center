"""Validate editor documents and resolve them into AWTRIX NG layouts."""

from collections.abc import Callable
from decimal import Decimal, ROUND_HALF_UP, localcontext
import math
import re
from typing import Any

from .charts import (
    CHART_WINDOWS, background_color, background_gradient_commands, chart_draw_commands, display_colors, gradient_color,
    progress_gradient_commands,
)
from .icon_pixels import ICON_SIZES, animated_icon, effect_frames, gif_data_url, icon_draw_commands, normalize_bitmap
from .raster_fonts import RASTER_FONTS, raster_text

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


def normalize_document(raw: dict) -> dict:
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
    app_background_layer = bool(_active_background(document) or document.get("background_animation"))
    if len(normalized) + app_background_layer + sum(_needs_background_layer(region) for region in normalized) > 16:
        raise InvalidLayout("Die Uhr erlaubt bis zu 16 Bereiche. Einige Hintergründe belegen einen zusätzlichen Bereich.")
    assets = bool(document.get("background_animation")) + sum(
        _uses_image(region) + bool(region.get("background_animation")) for region in normalized)
    if assets > 4:
        raise InvalidLayout("Die Uhr erlaubt bis zu vier animierte Bereiche pro Layout.")
    return document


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
        return region | {
            "font": font, "align": align, "scroll": raw.get("scroll", True) is True,
            "show_unit": raw.get("show_unit", True) is True,
            "decimals": decimals,
            "text": _string(raw.get("text", ""), 120, "Text und Präfix"),
            **({"unit_source": "custom"} if unit_source == "custom" else {}),
            **({"unit_text": unit_text} if unit_text else {}),
            **({"unit_space": False} if not unit_space else {}),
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
    return {entity for region in document["regions"]
            for entity in (region["entity"], *(rule.get("entity") for rule in region_rules(region))) if entity}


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
                  *, series=None, test: bool = False, display_settings=None) -> dict:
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
        reading = reading_for(region["entity"])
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
            if stops and reading and (level := _rule_number(reading[0].strip())) is not None:
                item["color"] = gradient_color(stops, level)
            value = region["text"]
            if region["entity"]:
                if reading is None or reading[0] in ("unknown", "unavailable", ""):
                    value = "—"
                else:
                    state, unit = reading
                    formatted = format_entity_number(state, region.get("decimals"))[:240]
                    if region.get("unit_source") == "custom":
                        unit = region.get("unit_text", "")
                    if region["show_unit"] and unit:
                        separator = " " if formatted and region.get("unit_space", True) else ""
                        formatted += separator + unit[:24]
                    parts = [value, formatted]
                    value = " ".join(part for part in parts if part)
            if animation:
                pixels = raster_text(value, region["font"], region["align"], width, height)
                if pixels:
                    mask = [None] * (width * height)
                    color = int(item["color"][1:], 16)
                    for x, y in zip(pixels[::2], pixels[1::2], strict=True):
                        mask[y * width + x] = color
                    content = {"icon": _animation_image(width, height, effect_frames(mask, animation))}
            elif region["font"] in RASTER_FONTS:
                pixels = raster_text(value, region["font"], region["align"], width, height)
                if pixels:
                    content = {"draw": [["pixels", item["color"], *pixels]]}
            else:
                content = {"text": value, "font": region["font"], "align": region["align"],
                           "scroll": "loop" if region["scroll"] else "static", "textCase": "asTyped"}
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
            if draw := chart_draw_commands(region, history.get("values", []), stops, gamma=display["gamma"]):
                content = {"draw": draw}
        elif region["type"] == "line":
            if not (background or background_gradient or animated_background):
                content = {"draw": [["rectFill", 0, 0, width, height, region["color"]]]}
        else:
            percent = progress_percent(reading, region["min"], region["max"]) if region["entity"] else region.get("fixed")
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
