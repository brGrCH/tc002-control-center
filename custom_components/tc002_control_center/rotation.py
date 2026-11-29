"""Translate the native app inventory into rotation edits."""

from collections import Counter

from .model import IDENTIFIER

TIMING_FIELDS = ("appDurationMs", "transitionDurationMs", "transitionEffect")
MAX_DURATION_MS = 2_147_483_647


class InvalidRotation(ValueError):
    """An editor command cannot be applied to the current rotation."""


def display_app(row: dict) -> bool:
    """Identify installed apps controlled by the normal display rotation."""
    return (row.get("present", True) and row.get("origin") in ("builtin", "pushed", "script")
            and not row.get("headless") and not row.get("ondemand"))


def rotation_rows(inventory: list[dict]) -> list[dict]:
    """Keep each installed, visible slot, including repeated app names."""
    return [row for row in inventory if display_app(row) and
            (row.get("inLoop") or row.get("scheduledHidden") or row.get("ruleHidden"))]


def app_row(inventory: list[dict], name: str | None) -> dict:
    """Find an installed and editable native app by identifier."""
    if not isinstance(name, str) or not IDENTIFIER.fullmatch(name):
        raise InvalidRotation("Wähle eine App von der Uhr aus.")
    for row in inventory:
        if row["name"] == name and display_app(row):
            return row
    raise InvalidRotation("Diese App ist in der Rotationsliste nicht mehr verfügbar.")


def reorder_payload(inventory: list[dict], requested: list[str]) -> dict:
    """Position reordered screen slots while retaining invisible slots and switches."""
    members = rotation_rows(inventory)
    current = [row["name"] for row in members]
    if Counter(requested) != Counter(current):
        raise InvalidRotation("Die neue Reihenfolge muss alle aktuellen Plätze genau einmal enthalten.")
    reordered = iter(requested)
    members_by_id = {id(row) for row in members}
    explicit = sorted((row for row in inventory if type(row.get("slot")) is int), key=lambda row: row["slot"])
    implicit = [row for row in members if row.get("slot") is None]
    slots = [next(reordered) if id(row) in members_by_id else row["name"] for row in explicit + implicit]
    disabled = list(dict.fromkeys(row["name"] for row in inventory
                                  if row.get("enabled") is False and row.get("origin") != "module"))
    return {"order": slots, "disabled": disabled}


def timing_patch(raw: dict, transitions: list[str]) -> dict:
    """Validate the clock settings this screen is allowed to change."""
    if not raw or raw.keys() - set(TIMING_FIELDS):
        raise InvalidRotation("Wähle mindestens eine Einstellung der Rotation aus.")
    for key, value in raw.items():
        if key == "transitionEffect":
            if not isinstance(value, str) or value not in transitions:
                raise InvalidRotation("Dieser Übergangseffekt ist auf der Uhr nicht verfügbar.")
        elif type(value) is not int or not 0 <= value <= MAX_DURATION_MS:
            raise InvalidRotation("Die Dauer liegt ausserhalb des zulässigen Bereichs.")
    return dict(raw)
