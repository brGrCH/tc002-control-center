"""Sample and draw numerical history on the 52 × 16 pixel grid."""

import math
from collections import defaultdict

CHART_WINDOWS = (60, 360, 1440)
SAMPLE_COUNT = 52
DISPLAY_GAMMA = 1.9
TC002_FIRST_LIGHT = 918 / 65535


def display_colors(settings):
    gamma, brightness = settings.get("gamma"), settings.get("brightness")
    neutral = settings.get("saturation", 100) == 100 and all(
        settings.get(key) in (None, "#FFFFFF", "#ffffff", 0xFFFFFF) for key in ("colorCorrection", "colorTint"))
    return {
        "gamma": float(gamma) if type(gamma) in (int, float) and 0.1 <= gamma <= 10 else DISPLAY_GAMMA,
        "brightness": brightness if type(brightness) is int and 0 <= brightness <= 255 else 255,
        "neutral": neutral,
    }


def _finite_state(state):
    try:
        value = float(state)
    except (TypeError, ValueError):
        return None
    return value if -1e12 <= value <= 1e12 else None


def sample_states(rows, end, window):
    """Use the last known state at each equally spaced point, including gaps."""
    start = end - window * 60
    step = (end - start) / (SAMPLE_COUNT - 1)
    changes = iter(rows)
    change = next(changes, None)
    current = None
    values = []
    for index in range(SAMPLE_COUNT):
        point = end if index == SAMPLE_COUNT - 1 else start + index * step
        while change is not None and change.last_updated_timestamp <= point:
            current = _finite_state(change.state)
            change = next(changes, None)
        values.append(current)
    return values


def peak_states(rows, end, window, columns):
    """Retain every observed peak in its visible time interval."""
    start = end - window * 60
    step = (end - start) / columns
    changes = iter(rows)
    change = next(changes, None)
    current = None
    for column in range(columns):
        boundary = start + step * column
        while change is not None and change.last_updated_timestamp <= boundary:
            current = _finite_state(change.state)
            change = next(changes, None)
        peak = current
        stop = start + step * (column + 1)
        while change is not None and (change.last_updated_timestamp < stop
                                       or column == columns - 1 and change.last_updated_timestamp <= end):
            current = _finite_state(change.state)
            if current is not None:
                peak = current if peak is None else max(peak, current)
            change = next(changes, None)
        yield peak


def bar_columns(region):
    width = region["box"][2]
    bar_width = min(width, region.get("bar_width", 1))
    return (width - bar_width) // (bar_width + region.get("bar_gap", 1)) + 1


def chart_keys(document):
    keys = set()
    for region in document["regions"]:
        if region["type"] == "chart":
            if region["entity"]:
                key = (region["entity"], region["window"])
                keys.add((*key, bar_columns(region)) if region["chart_type"] == "bar" else key)
            if other := region.get("secondary_entity"):
                keys.add((other, region["window"]))
        elif region.get("summary") and region["entity"] and not region.get("attribute"):
            keys.add((region["entity"], 60 if region["summary"] == "trend" else 0))
    return keys


def _line_pixels(pixels, x, y, target_x, target_y):
    rise = abs(target_y - y)
    run = target_x - x
    error = run - rise
    step = 1 if y < target_y else -1
    while (x, y) != (target_x, target_y):
        pixels.add((x, y))
        twice = 2 * error
        if twice > -rise:
            error -= rise
            x += 1
        if twice < run:
            error += run
            y += step
    pixels.add((target_x, target_y))


def _project_chart(region, values):
    """Project history and return its pixel coordinates and value scale."""
    if not values:
        return set(), 0, 0
    width, height = region["box"][2:]
    bars = region["chart_type"] == "bar"
    bar_width = min(width, region.get("bar_width", 1))
    stride = bar_width + region.get("bar_gap", 1)
    columns = (width - bar_width) // stride + 1 if bars else width
    if bars and len(values) > columns:
        values = [max((value for value in values[column * len(values) // columns:
                       (column + 1) * len(values) // columns] if value is not None), default=None)
                  for column in range(columns)]
    indices = [len(values) - 1]
    if columns > 1:
        indices = [math.floor(column * (len(values) - 1) / (columns - 1) + 0.5) for column in range(columns)]
    visible = [values[index] for index in indices if values[index] is not None]
    if not visible:
        return set(), 0, 0
    minimum = region["min"] if region["scale"] == "fixed" else min(visible)
    maximum = region["max"] if region["scale"] == "fixed" else max(visible)
    pixels = set()
    previous = None
    for column, index in enumerate(indices):
        value = values[index]
        if value is None:
            previous = None
            continue
        ratio = 0.5 if maximum == minimum else (value - minimum) / (maximum - minimum)
        y = height - 1 - math.floor(max(0, min(1, ratio)) * (height - 1) + 0.5)
        if bars:
            pixels.update((column * stride + x, row) for x in range(bar_width) for row in range(y, height))
        else:
            pixels.add((column, y))
            if previous is not None and all(item is not None for item in values[previous[2]:index + 1]):
                _line_pixels(pixels, previous[0], previous[1], column, y)
        previous = (column, y, index)
    thickness = region.get("line_width", 1)
    if not bars and thickness > 1:
        start = -((thickness - 1) // 2)
        offsets = range(start, start + thickness)
        available = {column for column, index in enumerate(indices) if values[index] is not None}
        pixels = {(x + dx, y + dy) for x, y in pixels for dx in offsets for dy in offsets
                  if x + dx in available and 0 <= y + dy < height}
    return pixels, minimum, maximum


def chart_pixels(region, values):
    """Return the uncoloured chart pixels in drawing order."""
    pixels, _, _ = _project_chart(region, values)
    return [coordinate for point in sorted(pixels) for coordinate in point]


def _color_hex(channels):
    return "#" + "".join(f"{math.floor(channel * 255 + 0.5):02X}" for channel in channels)


def _rgb(color):
    return [int(color[offset:offset + 2], 16) for offset in (1, 3, 5)]


def background_color(color, display):
    """Keep the red component of a violet background at the TC002's lowest light level."""
    if not display["neutral"] or not display["brightness"]:
        return color
    red, green, blue = _rgb(color)
    if not blue > red > green or 5 * (red - green) < 2 * (blue - green):
        return color
    gamma = display["gamma"]
    red_floor_code = math.ceil(blue * 0.5**(1 / gamma))
    if (red >= red_floor_code or (red / 255)**gamma * display["brightness"] / 255 >= TC002_FIRST_LIGHT / 2
            or (blue / 255)**gamma <= TC002_FIRST_LIGHT / 2):
        return color
    return f"#{red_floor_code:02X}{green:02X}{blue:02X}"


def gradient_color(stops, value, gamma=1):
    """Blend ordered stops, optionally in the display's linear light space."""
    if value <= stops[0]["value"]:
        return stops[0]["color"]
    for left, right in zip(stops, stops[1:]):
        if value <= right["value"]:
            ratio = (value - left["value"]) / (right["value"] - left["value"])
            pairs = zip(_rgb(left["color"]), _rgb(right["color"]), strict=True)
            if gamma == 1:
                return "#" + "".join(f"{math.floor(start + (end - start) * ratio + 0.5):02X}" for start, end in pairs)
            return _color_hex(((start / 255)**gamma * (1 - ratio) + (end / 255)**gamma * ratio)**(1 / gamma)
                              for start, end in pairs)
    return stops[-1]["color"]


def chart_draw_commands(region, values, stops, *, gamma=1):
    pixels, minimum, maximum = _project_chart(region, values)
    if not pixels:
        return []
    if not stops:
        return [["pixels", region["color"], *(coordinate for point in sorted(pixels) for coordinate in point)]]
    height = region["box"][3]
    colours = [gradient_color(stops, maximum - row / max(1, height - 1) * (maximum - minimum), gamma)
               for row in range(height)]
    grouped = defaultdict(list)
    for x, y in sorted(pixels):
        grouped[colours[y]].extend((x, y))
    return [["pixels", colour, *coordinates] for colour, coordinates in grouped.items()]


def background_gradient_commands(width, height, gradient, display):
    horizontal = gradient["direction"] == "horizontal"
    length = width if horizontal else height
    commands = []
    for offset in range(length):
        color = background_color(gradient_color(gradient["stops"], offset * 100 / max(1, length - 1)), display)
        if commands and commands[-1][-1] == color:
            commands[-1][3 if horizontal else 4] += 1
        else:
            band = [offset, 0, 1, height] if horizontal else [0, offset, width, 1]
            commands.append(["rectFill", *band, color])
    return commands


def progress_gradient_commands(region, percent, stops, *, draw_track=True):
    width, height = region["box"][2:]
    minimum, maximum = (region["min"], region["max"]) if region["entity"] else (0, 100)
    draw = [["rectFill", 0, 0, width, height, region["track"]]] if draw_track else []
    for x in range(width * percent // 100):
        value = minimum + x / max(1, width - 1) * (maximum - minimum)
        colour = gradient_color(stops, value)
        if len(draw) > int(draw_track) and draw[-1][-1] == colour:
            draw[-1][3] += 1
        else:
            draw.append(["rectFill", x, 0, 1, height, colour])
    return draw
