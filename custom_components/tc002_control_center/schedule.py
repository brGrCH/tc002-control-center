"""Validate weekly plans and calculate the latest due controls."""

from datetime import datetime, time, timedelta, timezone
import json
import math
import re

from .indicators import valid_effect, visible_color
from .model import ENTITY_ID, IDENTIFIER, InvalidLayout, compare_condition, normalize_comparison, normalize_gradient

WALL_TIME = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
DEFAULT_SENSOR = {"entity": "", "full_lux": 300, "min": 8, "max": 100}
DEFAULT_POWER_CONTROL = {"mode": "schedule", "entity": "", "off_delay": 60}
MAX_WEEKLY_RULES = 128
MAX_VISIBILITY_CONDITIONS = 6
MAX_INDICATOR_RULES = 6
# A window can disappear for one week when both ends fall in a clock change.
WEEKLY_HORIZON = 14


class InvalidSchedule(ValueError):
    """A schedule contains incompatible or missing inputs."""


def default_plan():
    return {"sensor": dict(DEFAULT_SENSOR), "power_control": dict(DEFAULT_POWER_CONTROL),
            "rules": [], "visibility_rules": [], "indicators": {}}


def percent(value):
    if type(value) is not int or not 0 <= value <= 100:
        raise InvalidSchedule("Die Helligkeit muss zwischen 0 und 100 % liegen.")
    return value


def to_device(value):
    return (percent(value) * 255 + 50) // 100


def from_device(value):
    return (value * 100 + 127) // 255 if type(value) is int else None


def sensor_target(raw_state, config):
    """Convert a lux reading into the configured brightness range."""
    try:
        lux = float(raw_state)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(lux) or lux < 0:
        return None
    ratio = min(1, lux / config["full_lux"])
    return to_device(math.floor(config["min"] + ratio * (config["max"] - config["min"]) + 0.5))


def _clock(value):
    if not isinstance(value, str) or not WALL_TIME.fullmatch(value):
        raise InvalidSchedule("Gib eine gültige Uhrzeit im Format Stunden und Minuten ein.")
    return value


def _weekdays(days):
    if not isinstance(days, list) or not days or any(type(day) is not int or not 0 <= day <= 6 for day in days):
        raise InvalidSchedule("Wähle mindestens einen Wochentag aus.")
    return sorted(set(days))


def normalize_window(raw):
    if not isinstance(raw, dict):
        raise InvalidSchedule("Das Zeitfenster ist ungültig.")
    start, end = _clock(raw.get("at")), _clock(raw.get("until"))
    if start == end:
        raise InvalidSchedule("Beginn und Ende eines Zeitfensters müssen unterschiedlich sein.")
    return {"at": start, "until": end, "days": _weekdays(raw.get("days"))}


def _resolve_wall_time(wall, tz, *, end=False):
    """Resolve an opening once, keep a window open through a repeated closing time."""
    first = wall.replace(tzinfo=tz).astimezone(timezone.utc)
    second = wall.replace(tzinfo=tz, fold=1).astimezone(timezone.utc)
    if first == second:
        return first
    if first.astimezone(tz).replace(tzinfo=None) == wall:
        return second if end else first

    # During a forward jump the two offsets bracket the transition in UTC.
    before, after = second, first
    while after - before > datetime.resolution:
        middle = before + (after - before) / 2
        if middle.astimezone(tz).replace(tzinfo=None) < wall:
            before = middle
        else:
            after = middle
    return after


def _week_occurrences(rule, local_now, lookback):
    start_time = time.fromisoformat(rule["at"])
    finish_time = time.fromisoformat(rule["until"]) if "until" in rule else None
    for back in range(lookback):
        day = local_now.date() - timedelta(days=back)
        if day.weekday() not in rule["days"]:
            continue
        wall_start = datetime.combine(day, start_time)
        start = _resolve_wall_time(wall_start, local_now.tzinfo)
        finish = None
        if finish_time is not None:
            end_day = day + timedelta(days=finish_time <= start_time)
            finish = _resolve_wall_time(datetime.combine(end_day, finish_time), local_now.tzinfo, end=True)
            if finish <= start:
                continue
        yield start, finish, wall_start


def within_windows(windows, local_now):
    now_utc = local_now.astimezone(timezone.utc)
    return any(start <= now_utc < end for rule in windows for start, end, _ in _week_occurrences(rule, local_now, 2))


def next_window_start(windows, local_now):
    """Return the next weekly opening, expressed in Home Assistant local time."""
    now = local_now.astimezone(timezone.utc)
    future = local_now + timedelta(days=WEEKLY_HORIZON)
    first = min((start for rule in windows for start, _, _ in _week_occurrences(rule, future, WEEKLY_HORIZON + 1)
                 if start > now), default=None)
    return first.astimezone(local_now.tzinfo).isoformat() if first is not None else None


def _normalize_power_control(raw):
    if not isinstance(raw, dict) or raw.get("mode") not in ("schedule", "entity", "motion"):
        raise InvalidSchedule("Wähle einen gültigen Modus für das Display.")
    mode, entity = raw["mode"], raw.get("entity", "")
    if mode == "schedule":
        return dict(DEFAULT_POWER_CONTROL)
    if not isinstance(entity, str) or len(entity) > 255 or not ENTITY_ID.fullmatch(entity):
        raise InvalidSchedule("Wähle eine Entität mit Ein- und Aus-Zustand für das Display.")
    delay = raw.get("off_delay", DEFAULT_POWER_CONTROL["off_delay"])
    if mode == "motion" and (type(delay) is not int or not 0 <= delay <= 86400):
        raise InvalidSchedule("Gib eine Ausschaltverzögerung zwischen 0 und 86400 Sekunden ein.")
    return {"mode": mode, "entity": entity,
            "off_delay": delay if mode == "motion" else DEFAULT_POWER_CONTROL["off_delay"]}


def power_target(control, weekly, state, now):
    """Combine the weekly overnight lockout with switch state or motion timeout."""
    if control["mode"] == "schedule":
        return weekly, None
    schedule_marker = weekly[0] if weekly else ""
    marker = json.dumps(control, sort_keys=True, separators=(",", ":")) + " " + schedule_marker
    if weekly and not weekly[1]:
        return (marker, False), None
    if state is None or state.state not in ("on", "off"):
        return None, None
    changed = state.last_changed.astimezone(timezone.utc)
    if state.state == "off" and control["mode"] == "motion":
        deadline = changed + timedelta(seconds=control["off_delay"])
        if now < deadline:
            return None, deadline
    return (f"{marker} {changed.isoformat()} {state.state}", state.state == "on"), None


def _normalize_visibility(values):
    if not isinstance(values, list) or len(values) > 128:
        raise InvalidSchedule("Die Liste der Sichtbarkeitsregeln ist ungültig.")
    names = set()
    normalized = []
    for rule in values:
        if not isinstance(rule, dict):
            raise InvalidSchedule("Die Sichtbarkeitsregel ist ungültig.")
        app, mode, match = rule.get("app"), rule.get("mode"), rule.get("match")
        if not isinstance(app, str) or not IDENTIFIER.fullmatch(app) or app in names:
            raise InvalidSchedule("Wähle eine eindeutige App für die Sichtbarkeitsregel.")
        raw_conditions = rule.get("conditions")
        if (mode not in ("show_when", "hide_when") or match not in ("all", "any")
                or not isinstance(raw_conditions, list) or not 1 <= len(raw_conditions) <= MAX_VISIBILITY_CONDITIONS):
            raise InvalidSchedule(f"Wähle einen Sichtbarkeitsmodus und 1 bis {MAX_VISIBILITY_CONDITIONS} Bedingungen.")
        conditions = []
        for raw in raw_conditions:
            try:
                comparison = ({"operator": "is_today"} if isinstance(raw, dict) and raw.get("operator") == "is_today"
                              else normalize_comparison(raw))
            except InvalidLayout as err:
                raise InvalidSchedule(str(err)) from err
            entity = raw.get("entity")
            if not isinstance(entity, str) or len(entity) > 255 or not ENTITY_ID.fullmatch(entity):
                raise InvalidSchedule("Wähle eine gültige Home-Assistant-Entität für jede Bedingung.")
            conditions.append(comparison | {"entity": entity})
        normalized.append({"app": app, "mode": mode, "match": match, "conditions": conditions})
        names.add(app)
    return normalized


def _matches_today(reading, local_now):
    """Compare the entity's calendar date in Home Assistant's time zone."""
    if not reading:
        return None
    try:
        stamp = datetime.fromisoformat(reading[0])
        if stamp.tzinfo is not None:
            stamp = stamp.astimezone(local_now.tzinfo)
    except (ValueError, OverflowError):
        return None
    return stamp.date() == local_now.date()


def visibility_target(rule, read_entity, local_now):
    """Return the gate and whether missing readings prevented a conclusive result."""
    values = []
    for condition in rule["conditions"]:
        reading = read_entity(condition["entity"])
        matches = (_matches_today(reading, local_now) if condition["operator"] == "is_today"
                   else compare_condition(condition, reading))
        values.append(matches)
    if rule["match"] == "all":
        matched = False if False in values else None if None in values else True
    else:
        matched = True if True in values else None if None in values else False
    allowed = matched is True if rule["mode"] == "show_when" else matched is not True
    return allowed, matched is None


def _normalize_indicator_rules(configs):
    if not isinstance(configs, dict) or configs.keys() - {"1", "2", "3"}:
        raise InvalidSchedule("Wähle einen der drei Indikatoren.")
    result = {}
    for number, config in configs.items():
        if not isinstance(config, dict) or type(config.get("enabled")) is not bool:
            raise InvalidSchedule("Wähle einen gültigen Modus für den Indikator.")
        rules = config.get("rules")
        if (not isinstance(rules, list) or len(rules) > MAX_INDICATOR_RULES
                or config["enabled"] and not rules):
            raise InvalidSchedule("Ein automatischer Indikator braucht 1 bis 6 Regeln.")
        if not rules and not config["enabled"]:
            continue
        normalized = []
        for raw in rules:
            rule = normalize_comparison(raw)
            entity, power = raw.get("entity"), raw.get("power")
            if not isinstance(entity, str) or len(entity) > 255 or not ENTITY_ID.fullmatch(entity):
                raise InvalidSchedule("Wähle eine gültige Home-Assistant-Entität für jede Bedingung.")
            if type(power) is not bool:
                raise InvalidSchedule("Wähle für jede Indikatorregel einen Schaltzustand.")
            rule.update(entity=entity, power=power)
            if power:
                effect, period, color = raw.get("effect"), raw.get("period"), raw.get("color")
                if not valid_effect(effect, period):
                    raise InvalidSchedule("Wähle einen gültigen Indikatoreffekt und eine Dauer von 1 bis 65535 ms.")
                if not visible_color(color):
                    raise InvalidSchedule("Wähle für den Indikator eine sichtbare Farbe im Format #RRGGBB.")
                rule.update(effect=effect, period=period, color=color.upper())
                if raw.get("gradient") is not None:
                    gradient = normalize_gradient(raw["gradient"])
                    if any(stop["color"] == "#000000" for stop in gradient["stops"]):
                        raise InvalidSchedule("Wähle für den Indikator eine sichtbare Farbe im Format #RRGGBB.")
                    rule["gradient"] = gradient
            normalized.append(rule)
        result[number] = {"enabled": config["enabled"], "rules": normalized}
    return result


def normalize_plan(raw, *, enforce_weekly_limit=True):
    """Normalize a complete editor document without depending on clock availability."""
    sensor = raw.get("sensor")
    rules = raw.get("rules")
    if not isinstance(sensor, dict) or not isinstance(rules, list):
        raise InvalidSchedule("Der Wochenplan ist ungültig.")
    if enforce_weekly_limit and len(rules) > MAX_WEEKLY_RULES:
        raise InvalidSchedule(f"Ein Wochenplan kann bis zu {MAX_WEEKLY_RULES} Regeln enthalten.")
    entity = sensor.get("entity", "")
    maximum_lux = sensor.get("full_lux")
    if not isinstance(entity, str) or (entity and not ENTITY_ID.fullmatch(entity)):
        raise InvalidSchedule("Wähle eine gültige Entität für den Helligkeitssensor.")
    if type(maximum_lux) not in (int, float) or not 0 < maximum_lux <= 1e9:
        raise InvalidSchedule("Der Lux-Wert für die maximale Helligkeit muss grösser als null sein.")
    minimum, maximum = percent(sensor.get("min")), percent(sensor.get("max"))
    if minimum > maximum:
        raise InvalidSchedule("Die minimale Helligkeit darf höchstens der maximalen entsprechen.")
    normalized = []
    ids = set()
    scalar_slots = set()
    for raw_rule in rules:
        if not isinstance(raw_rule, dict):
            raise InvalidSchedule("Eine Regel im Wochenplan ist ungültig.")
        key = raw_rule.get("id")
        kind = raw_rule.get("kind")
        if not isinstance(key, str) or not IDENTIFIER.fullmatch(key) or key in ids:
            raise InvalidSchedule("Die Wochenplan-Regel hat keine eindeutige ID.")
        ids.add(key)
        rule = {"id": key, "kind": kind, "days": _weekdays(raw_rule.get("days")), "at": _clock(raw_rule.get("at"))}
        if kind == "app":
            app, until = raw_rule.get("app"), _clock(raw_rule.get("until"))
            if not isinstance(app, str) or not IDENTIFIER.fullmatch(app):
                raise InvalidSchedule("Wähle eine App für das Zeitfenster aus.")
            if rule["at"] == until:
                raise InvalidSchedule("Beginn und Ende eines App-Zeitfensters müssen unterschiedlich sein.")
            rule |= {"app": app, "until": until}
        elif kind in ("power", "brightness", "volume", "alertVolume"):
            slots = {(kind, day, rule["at"]) for day in rule["days"]}
            if slots & scalar_slots:
                raise InvalidSchedule("Für Display oder Helligkeit gibt es zur gleichen Zeit bereits eine Regel.")
            scalar_slots.update(slots)
            value = raw_rule.get("value")
            if kind == "power" and type(value) is not bool:
                raise InvalidSchedule("Wähle für die Display-Regel Ein oder Aus.")
            if kind == "power" and raw_rule.get("until") not in (None, ""):
                until = _clock(raw_rule["until"])
                if rule["at"] == until:
                    raise InvalidSchedule("Beginn und Ende eines Display-Zeitfensters müssen unterschiedlich sein.")
                rule["until"] = until
            if kind == "brightness" and value == "sensor":
                if not entity:
                    raise InvalidSchedule("Wähle zuerst einen Helligkeitssensor aus.")
            elif kind in ("brightness", "volume", "alertVolume"):
                percent(value)
            rule["value"] = value
        else:
            raise InvalidSchedule("Dieser Typ von Wochenplan-Regel wird nicht unterstützt.")
        normalized.append(rule)
    return {"sensor": {"entity": entity, "full_lux": maximum_lux, "min": minimum, "max": maximum},
            "power_control": _normalize_power_control(raw.get("power_control", DEFAULT_POWER_CONTROL)),
            "rules": normalized, "visibility_rules": _normalize_visibility(raw.get("visibility_rules", [])),
            "indicators": _normalize_indicator_rules(raw.get("indicators", {}))}


def due_changes(rules, local_now):
    """Return the most recent weekly occurrence per control and its desired value."""
    return {key: (target["marker"], target["value"]) for key, target in weekly_targets(rules, local_now).items()}


def weekly_targets(rules, local_now):
    """Return the scheduled target and the rule supplying it."""
    now = local_now.astimezone(timezone.utc)
    groups = {}
    for rule in rules:
        key = f'app/{rule["app"]}' if rule["kind"] == "app" else rule["kind"]
        groups.setdefault(key, []).append(rule)

    result = {}
    for key, group in groups.items():
        latest = None
        active = None
        for rule in group:
            for start, end, wall_start in _week_occurrences(rule, local_now, WEEKLY_HORIZON + 1):
                if start > now:
                    continue
                # Touching windows start before an end takes effect. If a clock
                # change collapses starts to one instant, the later wall time wins.
                event = (start, 1, wall_start, rule["id"], rule.get("value"))
                if end is not None:
                    if end <= now:
                        event = (end, 0, None, rule["id"], not rule.get("value"))
                    elif active is None or event[:4] > active[:4]:
                        active = event
                if latest is None or event[:4] > latest[:4]:
                    latest = event
        if latest is not None:
            occurrence, is_start, _, rule_id, value = latest
            if key.startswith("app/") or (key == "power" and any("until" in rule for rule in group)):
                signature = sorted(group, key=lambda item: item["id"])
                if key.startswith("app/"):
                    value = active is not None
                elif not is_start and active is not None:
                    _, is_start, _, rule_id, value = active
            else:
                signature = next(rule for rule in group if rule["id"] == rule_id)
            marker = occurrence.isoformat() + " " + json.dumps(signature, sort_keys=True, separators=(",", ":"))
            result[key] = {"marker": marker, "value": value, "rule": rule_id, "phase": "start" if is_start else "end"}
    return result
