"""Clock input decoding and validation of locally assigned actions."""

import json
from time import monotonic

from .model import ENTITY_ID, IDENTIFIER, InvalidLayout

BUTTONS = ("left", "select", "right", "knob")
GESTURES = (*BUTTONS, *(f"{button}_hold" for button in BUTTONS), "clockwise", "counterclockwise")
INPUT_SIGNAL = "tc002_control_center_input"
ACTIONS = ("none", "display", "next", "previous", "app", "fix_app", "resume", "brighter", "dimmer",
           "louder", "quieter", "mute", "stop_alert", "ack_alert", "toggle_entity", "run_script",
           "scene", "dim_light", "brighten_light", "cycle_knob", "turn_forward", "turn_back")
TOGGLE_DOMAINS = {"light", "switch", "input_boolean"}
ENTITY_ACTIONS = {"toggle_entity": TOGGLE_DOMAINS, "run_script": {"script"}, "scene": {"scene"},
                  "dim_light": {"light"}, "brighten_light": {"light"}}
STEP_AXES = {"brighter": "brightness", "dimmer": "brightness", "louder": "volume", "quieter": "volume"}
TURN_ACTIONS = {*STEP_AXES, "next", "previous", "dim_light", "brighten_light", "turn_forward", "turn_back"}
ROTARY_MODES = ("apps", "brightness", "volume")


def normalize_bindings(raw):
    if not isinstance(raw, dict) or raw.keys() - set(GESTURES):
        raise InvalidLayout("Die Tastenbelegung ist ungültig.")
    bindings = {}
    for gesture, binding in raw.items():
        if not isinstance(binding, dict) or binding.get("action") not in ACTIONS:
            raise InvalidLayout("Wähle eine gültige Aktion für die Eingabe.")
        action = binding["action"]
        if action == "none":
            continue
        target = binding.get("target", "")
        if action in ("app", "fix_app"):
            if not isinstance(target, str) or not IDENTIFIER.fullmatch(target):
                raise InvalidLayout("Wähle eine App aus der Rotation aus.")
        elif action in ENTITY_ACTIONS:
            domains = ENTITY_ACTIONS[action]
            if (not isinstance(target, str) or len(target) > 255 or not ENTITY_ID.fullmatch(target)
                    or target.split(".", 1)[0] not in domains):
                raise InvalidLayout("Wähle eine passende Home-Assistant-Entität aus.")
        else:
            target = ""
        bindings[gesture] = {"action": action, "target": target}
    return bindings


class InputDecoder:
    """Separate live presses from the device's reconnect snapshots."""

    def __init__(self):
        self._released = set(BUTTONS)
        self._pressed = {}

    def reconnect(self, *, expect_snapshot=True):
        # A clock reconnect sends its current button states. A reconnect of
        # Home Assistant alone receives only future edges.
        self._released = set() if expect_snapshot else set(BUTTONS)
        self._pressed.clear()

    def button(self, button, payload):
        if button not in BUTTONS:
            return None
        if payload == "0":
            self._released.add(button)
            started = self._pressed.pop(button, None)
            if started is not None:
                elapsed = monotonic() - started
                if elapsed > 30:
                    return None
                return (f"{button}_hold" if elapsed >= 0.55 else button), 1
        elif payload == "1" and button in self._released:
            self._released.remove(button)
            self._pressed[button] = monotonic()
        return None

    @staticmethod
    def turn(payload):
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return None
        steps = data.get("turn") if isinstance(data, dict) else None
        if type(steps) is not int or not steps or abs(steps) > 2_147_483_648:
            return None
        return ("clockwise" if steps > 0 else "counterclockwise"), abs(steps)
