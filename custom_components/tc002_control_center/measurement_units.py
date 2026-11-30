"""Conversions shared by numeric source calculations and layout scales."""

_UNITS = {
    "W": ("power", 1, 0), "kW": ("power", 1000, 0), "MW": ("power", 1_000_000, 0),
    "Wh": ("energy", 1, 0), "kWh": ("energy", 1000, 0), "MWh": ("energy", 1_000_000, 0),
    "°C": ("temperature", 1, 0), "°F": ("temperature", 5 / 9, -32 * 5 / 9),
    "K": ("temperature", 1, -273.15),
}


def convert(value, source, target):
    """Convert like quantities, including absolute temperature offsets."""
    if source == target:
        return value
    left, right = _UNITS.get(source), _UNITS.get(target)
    if left is None or right is None or left[0] != right[0]:
        return None
    return (value * left[1] + left[2] - right[2]) / right[1]
