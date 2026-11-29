"""Validate and evaluate native AWTRIX indicators."""

import math

from .charts import gradient_color
from .model import COLOR, compare_condition

TIMING_FIELDS = ("blinkMs", "fadeMs")


def valid_effect(effect, period) -> bool:
    return effect in ("steady", "blink", "fade") and type(period) is int and 1 <= period <= 65535


def visible_color(color) -> bool:
    return isinstance(color, str) and COLOR.fullmatch(color) is not None and color != "#000000"


def indicator_on(color, effect, period) -> dict:
    return {"color": color.upper(), "blinkMs": period if effect == "blink" else 0,
            "fadeMs": period if effect == "fade" else 0}


def indicator_off(current) -> dict:
    return {"color": None, **{key: current[key] for key in TIMING_FIELDS}}


def parse_indicator(row) -> dict | None:
    if (not isinstance(row, dict) or type(row.get("on")) is not bool
            or not isinstance(row.get("color"), str) or not COLOR.fullmatch(row["color"])
            or any(type(row.get(field)) is not int or not 0 <= row[field] <= 65535 for field in TIMING_FIELDS)):
        return None
    return {"on": row["on"], "color": row["color"].upper(), "blinkMs": row["blinkMs"], "fadeMs": row["fadeMs"]}


def parse_indicators(rows) -> list[dict]:
    """Validate firmware status and normalize its RGB strings."""
    if not isinstance(rows, list) or len(rows) != 3:
        return []
    parsed = [parse_indicator(row) for row in rows]
    return parsed if all(parsed) else []


def indicator_target(config, read_entity):
    """Return the first matching action and its one-based rule number."""
    for index, rule in enumerate(config["rules"], 1):
        reading = read_entity(rule["entity"])
        if compare_condition(rule, reading) is not True:
            continue
        if not rule["power"]:
            return None, index
        color = rule["color"]
        gradient = rule.get("gradient")
        if gradient and gradient["enabled"]:
            try:
                value = float(reading[0])
            except ValueError:
                continue
            if not math.isfinite(value):
                continue
            color = gradient_color(gradient["stops"], value)
        return indicator_on(color, rule["effect"], rule["period"]), index
    return None, None
