"""Designed 52 × 16 layouts and their gallery sample values."""

import json
from pathlib import Path

# Chosen against the TC002 1.2.3 output table at brightness 20, 33 and 51 out of 255.
_PALETTE_GROUPS = {
    "background": {
        "black": ("Schwarz", "#000000"),
        "graphite": ("Graphit", "#585858"),
        "navy": ("Marineblau", "#303F89"),
        "petrol": ("Petrol", "#226877"),
        "forest": ("Waldgrün", "#347340"),
        "ochre": ("Ocker", "#7C742D"),
        "brick": ("Backstein", "#803333"),
        "plum": ("Pflaume", "#852A88"),
    },
    "accent": {
        "red": ("Rot", "#FF5264"),
        "orange": ("Orange", "#FFAA42"),
        "yellow": ("Gelb", "#FFF16B"),
        "green": ("Grün", "#45EE88"),
        "cyan": ("Türkis", "#4AEEE5"),
        "blue": ("Blau", "#559CFF"),
        "violet": ("Violett", "#C672FF"),
        "pink": ("Pink", "#FF77AD"),
        "white": ("Weiss", "#F5F4FF"),
    },
}
TC002_PALETTE = {
    group: [{"name": name, "color": color} for name, color in entries.values()]
    for group, entries in _PALETTE_GROUPS.items()
}
COLORS = {key: color for entries in _PALETTE_GROUPS.values() for key, (_, color) in entries.items()}


# Keep the 52 × 16 backgrounds black so critical details remain readable at night.
WHITE = COLORS["white"]
MINT = "#7CEBC6"
AMBER = "#FFCF80"
SKY = "#9CD2FF"
LILAC = "#CDB5FF"
RED = "#FF9199"
TRACK = "#303A4B"

_MOTIFS = json.loads((Path(__file__).parent / "frontend" / "template-icon-art.json").read_text(encoding="utf-8"))

STATE_ON_FULL = {
    "door": (".##########.", ".#++#.....#.", ".#+..#....#.", ".#+...#...#.", ".#+...#...#.", ".#+..+#...#.",
             ".#+..+#...#.", ".#+...#...#.", ".#+...#...#.", ".#+..#....#.", ".#++#.....#.", ".##########."),
}
STATE_OFF_FULL = {
    "motion": ("....++++....", "....++++....", "....+##+....", ".....##.....", "....####....", "...######...",
               "..##.##.##..", ".....##.....", "....####....", "....#..#....", "...##..##...", "............"),
    "bulb": ("....++++....", "..++....++..", ".+........+.", ".+........+.", ".+........+.", "..+......+..",
             "...+....+...", "....####....", "....++++....", "....####....", ".....++.....", "............"),
}

STATE_ON_MOTIFS = {
    "door": ("#######.", "#++#..#.", "#..#..#.", "#..#..#.", "#.+#..#.", "#..#..#.", "#..#..#.", "#######."),
    "motion": ("....##..", "....##..", ".+.##...", "..#.##+.", "...##...", "..#..#..", ".#....#.", "#....+.#"),
    "bulb": ("..+##+..", ".+####+.", "+######+", "..####..", "...##...", "..++++..", "...##...", "........"),
}
STATE_OFF_MOTIFS = {
    "motion": ("...++...", "...++...", "...##...", "..####..", "..####..", "...##...", "..#..#..", "..#..#.."),
    "bulb": ("...++...", "..#..#..", ".#....#.", ".#....#.", "..#..#..", "...##...", "..++++..", "........"),
}


def _icon(key, motif, x, y, *, size=8, rows=None, colors=None, **style):
    art = _MOTIFS[motif]
    name = art["name"]
    main, accent = colors or (art["main"], art["accent"])
    picture = rows or art["sizes"][str(size)]
    swatches = {"#": int(main[1:], 16), "+": int(accent[1:], 16), ".": None}
    bitmap = {"name": name, "width": size, "height": size,
              "pixels": [swatches[pixel] for row in picture for pixel in row]}
    return {"id": key, "type": "icon", "box": [x, y, size, size], "bitmap": bitmap, "icon_size": size, **style}


def _text(key, box, *, caption="", color=WHITE, font="matrix-chunky8", decimals=0, show_unit=True, **style):
    return {"id": key, "type": "text", "box": list(box), "text": caption, "color": color, "font": font,
            "scroll": False, "fit_text": True, "decimals": decimals, "show_unit": show_unit, "unit_space": False, **style}


def _gradient(*points):
    return {"enabled": True, "stops": [{"value": value, "color": color} for value, color in points]}


AIR = _gradient((400, MINT), (800, AMBER), (1200, RED))
TEMP = _gradient((14, SKY), (21, MINT), (28, AMBER))
ROOM_TEMPERATURE = _gradient((10, "#128BFF"), (22, "#32E096"), (34, "#FF855F"))
ROOM_HUMIDITY = _gradient((0, "#FF980A"), (45, "#60ED9C"), (100, "#75BBFF"))
ROOM_TEMPERATURE_TEXT = _gradient((10, SKY), (22, MINT), (34, AMBER))
ROOM_HUMIDITY_TEXT = _gradient((0, AMBER), (45, "#A6EBC0"), (100, SKY))
NET_POWER = _gradient((-500, SKY), (0, WHITE), (500, MINT))
BATTERY = _gradient((15, RED), (50, AMBER), (90, MINT))
SOLAR = _gradient((0, LILAC), (600, AMBER), (1400, "#FFF16B"))
CONSUMPTION = _gradient((0, SKY), (800, "#559CFF"))
WATER = _gradient((0, MINT), (4, SKY), (10, LILAC))
RAIN = _gradient((0, MINT), (1.5, SKY), (4.5, LILAC))
SIGNAL = _gradient((-90, RED), (-70, AMBER), (-48, MINT))
LEVEL_A = _gradient((0, SKY), (50, LILAC), (100, AMBER))
POWER_READING = {"decimals": 2, "unit_auto": True}
POWER_COMPARE = {"decimals": 2, "display_unit": "kW"}
TEMPERATURE = {"decimals": 1, "scale_unit": "°C"}


def _bar(key, box, minimum, maximum, gradient, *, power=False):
    return {"id": key, "type": "bar", "box": list(box), "min": minimum, "max": maximum,
            "track": TRACK, "gradient": gradient, **({"unit_auto": True} if power else {})}


def _chart(gradient, minimum, maximum, *, window=60, kind="line", power=False):
    return {"id": "history", "type": "chart", "box": [2, 9, 48, 7], "window": window, "chart_type": kind,
            "gradient": gradient, "bar_width": 2, "bar_gap": 1, **({"unit_auto": True} if power else {}),
            **({"scale": "fixed", "min": minimum, "max": maximum} if minimum is not None else {})}


def _binding(regions, device_class, unit, state, values=(), *, label=None, required=False):
    binding = {"regions": regions.split(), "source": "", "device_class": device_class, "unit": unit}
    if label:
        binding["label"] = label
    if required:
        binding["required"] = True
    example = {"state": state}
    if values:
        example["values"] = list(values)
    return binding, example


def _design(name, description, regions, *inputs, category="values"):
    return {"document": {"name": name, "background": COLORS["black"], "regions": regions},
            "description": description, "category": category, "bindings": [binding for binding, _ in inputs],
            "examples": [example for _, example in inputs]}


PAIR_COLUMNS = ((1, 24), (27, 24))
GAUGE_COLUMNS = ((0, 25), (27, 25))

_COMPACT_MOTIFS = {
    "temperature": ("...##...", "...#+...", "...#+...", "...#+...", "..#+##..", "...##..."),
    "water": ("...#....", "...##...", "..###+..", "..#+##..", "..##+#..", "...##..."),
    "air": ("..+++...", ".+...++.", "........", "..++++..", ".#....##", "........"),
    "sun": ("...##...", ".#....#.", "..++++..", "#.++++.#", ".#.++.#.", "...##..."),
    "battery": (".#####..", "#.....#.", "#+++..##", "#+++..##", "#.....#.", ".#####.."),
}


def _compact_icon(key, motif, x):
    rows = _COMPACT_MOTIFS[motif]
    icon = _icon(key, motif, x, 0, rows=(*rows, "........", "........"), valign="start")
    icon["box"][3] = len(rows)
    return icon


def _cells(*cells):
    regions = []
    for (key, motif, style), (x, width) in zip(cells, PAIR_COLUMNS, strict=True):
        if motif:
            regions.append(_icon(f"{key}-icon", motif, x + (width - 8) // 2, 0))
        regions.append(_text(key, (x, 9 if motif else 0, width, 7 if motif else 16),
                             **({"font": "matrix-chunky6x"} | style)))
    return regions


def _comparison_bars():
    return [
        _text("a", (1, 0, 24, 11), color=SKY),
        _text("b", (27, 0, 24, 11), color=MINT),
        _bar("a-scale", (1, 13, 24, 3), 0, 100, _gradient((0, SKY), (100, SKY))),
        _bar("b-scale", (27, 13, 24, 3), 0, 100, _gradient((0, MINT), (100, MINT))),
    ]


def _gauges(*cells, columns=GAUGE_COLUMNS):
    """Give each measurement its own independently bound scale."""
    regions = []
    for (key, motif, style, scale), (x, width) in zip(cells, columns, strict=True):
        regions.extend((_compact_icon(f"{key}-icon", motif, x + (width - 8) // 2),
                        _text(key, (x, 7, width, 6), **({"font": "matrix-chunky6x"} | style))))
        if scale:
            minimum, maximum, gradient = scale
            bar = _bar(f"{key}-scale", (x, 14, width, 2), minimum, maximum, gradient)
            if "scale_unit" in style:
                bar["scale_unit"] = style["scale_unit"]
            regions.append(bar)
    return regions


def _room_gauges():
    return _gauges(
        ("temperature", "temperature", {**TEMPERATURE, "display_unit": "°C", "unit_source": "custom",
                                        "unit_text": "°", "gradient": ROOM_TEMPERATURE_TEXT}, (10, 34, ROOM_TEMPERATURE)),
        ("humidity", "water", {"gradient": ROOM_HUMIDITY_TEXT}, (0, 100, ROOM_HUMIDITY)),
    )


def _rows(*rows):
    regions = []
    for (key, motif, style), y in zip(rows, (0, 8), strict=True):
        regions.extend((_icon(f"{key}-icon", motif, 2, y, size=8),
                        _text(key, (12, y, 38, 8), **style)))
    return regions


def _reading(motif, *, height=16, **style):
    large = height == 16
    size = 12 if large else 8
    text_start = 16 if large else 12
    preferred = {16: "chunky-display-12", 11: "matrix-chunky8x6", 8: "matrix-chunky8"}
    return [_icon("symbol", motif, 2, (height - size) // 2, size=size),
            _text("reading", (text_start, 0, 50 - text_start, height), **({"font": preferred[height]} | style))]


def _meter(motif, minimum, maximum, gradient, *, key="bar", **style):
    reading = _reading(motif, height=11, gradient=gradient, **style)
    bar = _bar(key, (2, 13, 48, 3), minimum, maximum, gradient)
    if style.get("scale_unit"):
        bar["scale_unit"] = style["scale_unit"]
    return [*reading, bar]


def _history(motif, gradient, minimum, maximum, *, decimals=0, window=60, kind="line", power=False, scale_unit=None):
    style = (POWER_READING if power else {"decimals": decimals}) | ({"scale_unit": scale_unit} if scale_unit else {})
    reading = _reading(motif, height=8, gradient=gradient, **style)
    chart = _chart(gradient, minimum, maximum, window=window, kind=kind, power=power)
    if scale_unit:
        chart["scale_unit"] = scale_unit
    return [*reading, chart]


def _with_page(design, name, regions):
    design["document"].update(pages=[{"name": name, "regions": regions}], page_interval=4)
    return design


def _power_pair():
    regions = _cells(("solar", "sun", {"color": AMBER, **POWER_COMPARE}),
                     ("load", "bolt", {"color": SKY, **POWER_COMPARE}))
    regions[2] = _icon("load-icon", "bolt", 35, 0, colors=(SKY, "#559CFF"))
    return regions


def _state(key, motif, on, off, *, box=(16, 0, 34, 16), icon=(2, 2), attention=True):
    on_color, off_color = (RED, MINT) if attention else (MINT, LILAC)
    if motif == "bulb":
        on_color = AMBER
    large = box[3] == 16
    size = 12 if large else 8
    on_rows = (STATE_ON_FULL if large else STATE_ON_MOTIFS).get(motif)
    off_rows = (STATE_OFF_FULL if large else STATE_OFF_MOTIFS).get(motif)
    active = _icon(f"{key}-icon", motif, *icon, size=size, rows=on_rows, colors=(on_color, AMBER if attention else WHITE))
    idle = _icon(f"{key}-icon", motif, *icon, size=size, rows=off_rows, colors=(off_color, SKY))
    idle["rules"] = [{"operator": "equals", "threshold": "on", "effects": {"bitmap": active["bitmap"]}}]
    font = "matrix-chunky8x" if large else "matrix-chunky6x"
    return [idle, _text(key, box, show_unit=False, font=font, rules=[
        {"operator": "equals", "threshold": "on", "effects": {"text": on, "color": on_color}},
        {"operator": "equals", "threshold": "off", "effects": {"text": off, "color": off_color}},
    ])]


def _charging_icon(size=12):
    idle = _icon("charge", "battery", 2, 2 if size == 12 else 1, size=size)
    bitmap = idle["bitmap"]
    frames = []
    for end in ((3, 5, 7, 8) if size == 12 else (2, 3, 4, 5)):
        pixels = bitmap["pixels"].copy()
        for y in (range(4, 8) if size == 12 else range(3, 5)):
            for x in (range(2, 9) if size == 12 else range(1, 6)):
                pixels[y * size + x] = int((AMBER if x == end else MINT)[1:], 16) if x <= end else None
        frames.append({"pixels": pixels, "delay_ms": 420})
    return idle | {"rules": [{"entity": "", "operator": "equals", "threshold": "on",
                             "effects": {"bitmap": bitmap | {"name": "Akku lädt", "frames": frames}}}]}


DESIGNED_TEMPLATES = {
    "aurora-air": _design("CO₂ nach Luftqualität", "Luftsymbol und Schriftfarbe von Mint bis Rot.", _reading("air", gradient=AIR),
        _binding("reading", "carbon_dioxide", "ppm", "1085", label="CO₂")),
    "co2-bar": _design("CO₂ mit Luftskala", "CO₂-Farbe und Balken bis 1200 ppm.", _meter("air", 400, 1200, AIR), _binding("reading bar", "carbon_dioxide", "ppm", "925", label="CO₂")),
    "thermal-band": _design("Temperatur mit Wärmeskala", "Komfortbereich 14–28 °C. Die Grenzen lassen sich im Editor ändern.",
        _meter("temperature", 14, 28, TEMP, key="ramp", **TEMPERATURE),
        _binding("reading ramp", "temperature", "", "25.3", label="Temperatur")),
    "humidity-icon": _design("Luftfeuchte mit Tropfen", "Luftfeuchte als gut lesbarer Prozentwert.", _reading("water", color=SKY),
        _binding("reading", "humidity", "%", "54", label="Luftfeuchte")),
    "battery-icon": _design("Akku mit Ladeskala", "Akkuladung von 0 bis 100 %. Mit optionaler Ladeanimation.",
        [_charging_icon(8), *_meter("battery", 0, 100, BATTERY)[1:]],
        _binding("reading bar", "battery", "%", "78", label="Akkustand"),
        _binding("charge:0", "battery_charging", "", "off", label="Ladesensor (optional)")),
    "battery-neon": _design("Akku lädt", "Das mehrfarbige Batteriesymbol bewegt sich bei aktivem Ladesensor.", [
        _charging_icon(), _text("reading", (16, 0, 34, 16), font="chunky-display-12", gradient=BATTERY),
    ], _binding("reading", "battery", "%", "84", label="Akkustand"),
       _binding("charge:0", "battery_charging", "", "on", label="Ladesensor")),
    "solar-arc": _design("Solarleistung im Verlauf", "Sonnensymbol und farbige Leistungskurve über sechs Stunden.",
        _history("sun", SOLAR, None, None, window=360, power=True),
        _binding("reading history", "power", "W", "1120",
                 (55, 100, 180, 320, 480, 730, 865, 1030, 1280, 1420, 1350, 1120), label="Solarleistung"), category="charts"),
    "energy-bars": _design("Verbrauchsspitzen", "Live-Leistung oben. Jede Säule zeigt die höchste Leistung ihres Zeitintervalls in der letzten Stunde.",
        _history("bolt", CONSUMPTION, None, None, kind="bar", power=True),
        _binding("reading history", "power", "W", "765",
                 (130, 420, 250, 660, 320, 590, 400, 870, 620, 970, 520, 765), label="Stromverbrauch"), category="charts"),
    "rain-window": _design("Regenintensität im Verlauf", "Regenwolke und Kurve von schwachem bis starkem Regen.",
        _history("rain", RAIN, None, None, decimals=1),
        _binding("reading history", "precipitation_intensity", "mm/h", "2.8",
                 (0, 0, .15, .3, 1.1, 2.1, 3.9, 3.4, 1.6, 1.3, 2.45, 2.8), label="Regenintensität"), category="charts"),
    "hydro-meter": _design("Wasserdurchfluss im Verlauf", "Durchfluss mit einem Verlauf von Mint über Blau bis Violett.",
        _history("flow", WATER, None, None, decimals=1),
        _binding("reading history", "volume_flow_rate", "L/min", "8.4",
                 (0, 1, 2.5, 6, 10, 5, 3.5, 2, 5, 8.2, 11, 9.5, 8.4), label="Wasserdurchfluss"), category="charts"),
    "signal-wave": _design("WLAN-Signal im Verlauf", "Farbige Signalstärke und Kurve der letzten Stunde.",
        _history("wifi", SIGNAL, -90, -40),
        _binding("reading history", "signal_strength", "dBm", "-58",
                 (-85, -79, -69, -79, -67, -59, -63, -55, -51, -47, -55, -58), label="Signalstärke"), category="charts"),
    "air-history": _design("CO₂ im Verlauf", "Luftqualität und Farbschwellen in einem Stundenverlauf.",
        _history("air", AIR, None, None),
        _binding("reading history", "carbon_dioxide", "ppm", "850",
                 (450, 600, 730, 850, 1050, 1290, 1020, 980, 720, 840, 890, 850), label="CO₂"), category="charts"),
    "temperature-history": _design("Temperatur im Verlauf", "Temperaturverlauf der letzten sechs Stunden.",
        _history("temperature", TEMP, None, None, decimals=1, window=360, scale_unit="°C"),
        _binding("reading history", "temperature", "", "22.4",
                 (17, 18, 19, 19, 21, 23, 24, 26, 24, 23, 22.4), label="Temperatur"), category="charts"),
    "plant-moisture": _design("Pflanzenfeuchte", "Zeigt, wie viel Feuchte der Bodenfühler meldet. Die Skala reicht von 0 bis 100 %.",
        _meter("sprout", 0, 100, _gradient((0, "#E9AC65"), (55, "#76E68D"), (100, SKY))),
        _binding("reading bar", "moisture", "%", "42", label="Bodenfeuchte")),
    "climate-duet": _design("Raumklima kompakt", "Nur Temperatur und Luftfeuchte, mit Platz für das vollständige °C oder °F.",
        _rows(("temperature", "temperature", {"color": AMBER, **TEMPERATURE}), ("humidity", "water", {"color": SKY})),
        _binding("temperature", "temperature", "", "21.7", label="Temperatur"),
        _binding("humidity", "humidity", "%", "44", label="Luftfeuchte")),
    "energy-dual": _design("Solar und Akku", "Momentane Solarleistung und der Ladestand als eigene 0–100-%-Skala.",
        _gauges(("power", "sun", {"color": AMBER, **POWER_READING}, None),
                ("battery-value", "battery", {"gradient": BATTERY}, (0, 100, BATTERY))),
        _binding("power", "power", "W", "1430", label="Solarleistung"),
        _binding("battery-value battery-value-scale", "battery", "%", "79", label="Akkustand")),
    "temperature-zones": _design("Drinnen und draussen", "Zwei Temperaturwerte im selben Format.",
        _rows(("indoor", "home", {"decimals": 1, "color": MINT, "display_unit": "°C"}),
              ("outdoor", "temperature", {"decimals": 1, "color": SKY, "display_unit": "°C"})),
        _binding("indoor", "temperature", "", "22.6", label="Temperatur drinnen"),
        _binding("outdoor", "temperature", "", "-4.8", label="Temperatur draussen")),
    "power-compare": _design("Solar und Stromverbrauch", "Zwei gleich grosse Werte in kW.",
        _power_pair(), _binding("solar", "power", "W", "1248", label="Solarleistung"),
        _binding("load", "power", "W", "860", label="Stromverbrauch")),
    "light-humidity": _design("Licht und Luftfeuchte", "Lichtstärke in Lux und Feuchte in Prozent.",
        _rows(("lux", "bulb", {"color": AMBER}), ("humidity", "water", {"color": SKY})),
        _binding("lux", "illuminance", "lx", "1840", label="Beleuchtungsstärke in Lux"),
        _binding("humidity", "humidity", "%", "57", label="Luftfeuchte")),
    "energy-meter": _design("Leistung und Zählerstand", "Momentanleistung und Zählerstand in zwei Zeilen.",
        _rows(("power", "bolt", {"color": SKY, **POWER_READING}), ("total", "levels", {"decimals": 1, "display_unit": "kWh"})),
        _binding("power", "power", "W", "678", label="Momentanleistung"),
        _binding("total", "energy", "kWh", "4621.8", label="Zählerstand in kWh")),
    "dual-bars": _design("Zwei Vergleichsbalken", "Zwei Prozentwerte mit gemeinsamer Skala von 0 bis 100 %.",
        _comparison_bars(),
        _binding("a a-scale", "", "%", "78", label="Wert A (%)"),
        _binding("b b-scale", "", "%", "46", label="Wert B (%)")),
    "climate-dual-bars": _design("Raumklima mit Skalen", "Temperatur auf 10–34 °C und Luftfeuchte auf 0–100 %, jeweils mit eigenem Farbverlauf.",
        _room_gauges(),
        _binding("temperature temperature-scale", "temperature", "", "21.7", label="Temperatur"),
        _binding("humidity humidity-scale", "humidity", "%", "44", label="Luftfeuchte")),
    "air-humidity-bars": _design("Lüften im Blick", "CO₂ und Luftfeuchte gemeinsam sehen. Grün liegt bei niedrigerem CO₂ und mittlerer Feuchte.",
        _gauges(("co2", "air", {"gradient": AIR}, (400, 1600, AIR)),
                ("humidity", "water", {"gradient": ROOM_HUMIDITY_TEXT}, (0, 100, ROOM_HUMIDITY)),
                columns=((0, 31), (33, 19))),
        _binding("co2 co2-scale", "carbon_dioxide", "ppm", "1085", label="CO₂"),
        _binding("humidity humidity-scale", "humidity", "%", "61", label="Luftfeuchte")),
    "solar-battery-bars": _with_page(_design("Solar und Akku mit Ladeskala", "Solarleistung und Akkustand auf zwei Seiten.",
        _reading("sun", color=AMBER, **POWER_READING), _binding("reading", "power", "W", "1120", label="Solarleistung"),
        _binding("1/reading 1/bar", "battery", "%", "76", label="Akkustand")),
        "Akkustand", _meter("battery", 0, 100, BATTERY)),
    "solar-load-bars": _design("Solarüberschuss", "Solarleistung minus Hausverbrauch. Plus zeigt Überschuss, Minus zeigt fehlende Leistung.", [
        _icon("solar", "sun", 2, 2, size=12),
        _text("net", (16, 0, 34, 11), gradient=NET_POWER, font="matrix-chunky8x6",
              operation="subtract", secondary_entity="", show_sign=True, **POWER_READING),
        _text("label", (16, 11, 34, 5), caption="PV-SALDO", show_unit=False, font="small", color=LILAC),
    ], _binding("net", "power", "W", "1820", label="Solarleistung", required=True),
       _binding("net/secondary", "power", "W", "640", label="Hausverbrauch", required=True)),
    "air-trio": _with_page(_design("CO₂, Temperatur und Luftfeuchte", "CO₂ gross und das Raumklima auf einer zweiten Seite.",
        _reading("air", gradient=AIR), _binding("reading", "carbon_dioxide", "ppm", "1085", label="CO₂"),
        _binding("1/temperature 1/temperature-scale", "temperature", "", "21.7", label="Temperatur"),
        _binding("1/humidity 1/humidity-scale", "humidity", "%", "44", label="Luftfeuchte")),
        "Raumklima", _room_gauges()),
    "energy-trio": _with_page(_design("Solar, Verbrauch und Akku", "Leistungsvergleich und Akkustand auf zwei Seiten.", _power_pair(),
        _binding("solar", "power", "W", "1270", label="Solarleistung"),
        _binding("load", "power", "W", "863", label="Stromverbrauch"),
        _binding("1/reading 1/bar", "battery", "%", "84", label="Akkustand")),
        "Akkustand", _meter("battery", 0, 100, BATTERY)),
    "weather-trio": _with_page(_design("Temperatur, Feuchte und Regen", "Aussenklima und gemessene Regenmenge auf zwei Seiten.",
        _cells(("temperature", "temperature", {"color": AMBER, **TEMPERATURE}), ("humidity", "water", {"color": SKY})),
        _binding("temperature", "temperature", "", "-3", label="Aussentemperatur"),
        _binding("humidity", "humidity", "%", "86", label="Luftfeuchte"),
        _binding("1/reading", "precipitation", "mm", "12.4", label="Regenmenge in Millimetern")),
        "Regenmenge", _reading("rain", decimals=1, color=SKY)),
    "comfort-zones": _with_page(_design("Drei Raumtemperaturen", "Wohnzimmer, Bad und Schlafzimmer auf zwei Seiten.",
        _rows(("living", "home", {"decimals": 1, "display_unit": "°C"}),
              ("bath", "bath", {"decimals": 1, "display_unit": "°C"})),
        _binding("living", "temperature", "", "22.6", label="Wohnzimmer"),
        _binding("bath", "temperature", "", "23.2", label="Bad"),
        _binding("1/sleep", "temperature", "", "19.3", label="Schlafzimmer")),
        "Schlafzimmer", _rows(("sleep", "bed", {"decimals": 1, "display_unit": "°C"}),
                            ("living", "home", {"decimals": 1, "display_unit": "°C"}))[:2]),
    "triple-values": _with_page(_design("Drei freie Werte", "Ein Hauptwert und zwei weitere Messwerte auf Seite 2.",
        [_text("main", (2, 0, 48, 16), font="chunky-display-14", decimals=None)],
        _binding("main", "", "", "1486", label="Wert A"),
        _binding("1/second", "", "", "128", label="Wert B"),
        _binding("1/third", "", "", "72", label="Wert C")),
        "Weitere Werte", [_text("second", (2, 0, 48, 8), color=SKY, decimals=None),
                          _text("third", (2, 8, 48, 8), color=LILAC, decimals=None)]),
    "door-state": _design("Tür offen oder zu", "AUF und ZU mit unterscheidbaren Türsymbolen.",
        _state("status", "door", "AUF", "ZU"),
        _binding("status status-icon", "door", "", "on", label="Türkontakt"), category="states"),
    "motion-state": _design("Bewegung im Raum", "Text und Symbol wechseln mit dem Bewegungsmelder.",
        _state("status", "motion", "AKTIV", "RUHIG", attention=False),
        _binding("status status-icon", "motion", "", "on", label="Bewegungsmelder"), category="states"),
    "light-state": _design("Licht an oder aus", "Lichtsymbol und kurze Zustandsanzeige.",
        _state("status", "bulb", "AN", "AUS", attention=False),
        _binding("status status-icon", "", "", "on", label="Licht oder Schalter"), category="states"),
    "home-duo": _design("Tür und Bewegung", "Zwei Sensorzustände nebeneinander mit passenden Icons.", [
        *_state("door", "door", "AUF", "ZU", box=(1, 9, 24, 7), icon=(9, 0)),
        *_state("motion", "motion", "AKTIV", "RUHIG", box=(27, 9, 24, 7), icon=(35, 0), attention=False),
    ], _binding("door door-icon", "door", "", "off", label="Türkontakt"),
       _binding("motion motion-icon", "motion", "", "on", label="Bewegungsmelder"), category="states"),
    "moon-quiet": _design("Ruhezeit", "Mondsichel und zentrierter Text.", [
        _icon("symbol", "moon", 2, 2, size=12), _text("title", (16, 0, 34, 16), caption="RUHE", font="chunky-display-10", color=LILAC),
    ], category="states"),
    "focus-pixel": _design("Fokus", "Fokussymbol und kurzer Hinweis.", [
        _icon("symbol", "focus", 2, 2, size=12), _text("title", (16, 0, 34, 16), caption="FOKUS", font="chunky-display-10", color=MINT),
    ], category="states"),
}


BASIC_TEMPLATES = {
    "large-reading": _design("Ein grosser Messwert", "Ein Wert in grosser Chunky-Schrift.", [
        _text("reading", (2, 0, 48, 16), font="chunky-display-14", decimals=1),
    ], _binding("reading", "", "", "24.2", label="Messwert"), category="basics"),
    "reading-history": _design("Freier Messwert mit Verlauf", "Anpassbare Skala für einen beliebigen Sensor.",
        _history("levels", LEVEL_A, None, None),
        _binding("reading history", "", "", "42", (12, 18, 15, 28, 35, 32, 49, 50, 42), label="Messwert"), category="basics"),
    "room-climate": _design("Zwei freie Messwerte", "Zwei gleich breite Spalten mit frei wählbaren Quellen.", [
        *_cells(("temperature", None, {"decimals": None}), ("humidity", None, {"decimals": None})),
    ], _binding("temperature", "", "", "22.4", label="Linker Messwert"),
       _binding("humidity", "", "", "54", label="Rechter Messwert"), category="basics"),
    "chunky-large": _design("Grosse Ziffern", "Eine Zahl ohne Einheit in bis zu 16 Pixel hoher Schrift.", [
        _text("reading", (2, 0, 48, 16), font="chunky-display-16", show_unit=False),
    ], _binding("reading", "", "", "925", label="Messwert"), category="basics"),
}


def _prepared_app(name, description, regions, domain, label, refs, example, **layout):
    design = _design(name, description, regions, (
        {"regions": refs, "source": "", "device_class": "", "unit": "", "domain": domain, "label": label,
         "required": True, **({"feature": "hourly"} if domain == "weather" else {})},
        example,
    ), category="ready")
    design["document"].update(layout)
    return design


def _weather_page(index):
    return {
        "name": f"{index + 1} h",
        "background": "#000000",
        "regions": [
            _text("hour", (1, 0, 24, 7), attribute=f"tc002_forecast_time_{index}", color=LILAC, show_unit=False),
            _compact_icon("rain-icon", "water", 26),
            _text("rain", (35, 0, 17, 7), attribute=f"tc002_forecast_rain_{index}", color=SKY),
            _text("temperature", (1, 8, 50, 8), attribute=f"tc002_forecast_temperature_{index}",
                  color=AMBER, font="matrix-chunky8x6"),
        ],
    }


READY_TEMPLATES = {
    "hourly-weather": _prepared_app(
        "Wetter der nächsten Stunden", "Drei Seiten mit Uhrzeit, Temperatur und Regenwahrscheinlichkeit.",
        _weather_page(0)["regions"], "weather", "Wetterentität (Stundenprognose)",
        [f"{str(index) + '/' if index else ''}{key}" for index in range(3) for key in ("hour", "rain", "temperature")],
        {"state": "cloudy", "feeds": {
            f"tc002_forecast_{field}_{index}": {"value": value, "unit": unit}
            for index, (hour, rain, degrees) in enumerate((("14:00", 70, -4), ("15:00", 60, -3), ("16:00", 30, -2)))
            for field, value, unit in (("time", hour, ""), ("rain", rain, "%"), ("temperature", degrees, "°C"))
        }},
        pages=[_weather_page(1), _weather_page(2)], page_interval=4,
    ),
    "now-playing": _prepared_app(
        "Aktueller Titel", "Zeigt den Titel oder Sender des Mediaplayers als Lauftext.",
        [_icon("music-icon", "music", 2, 2, size=12),
         _text("title", (16, 0, 34, 16), attribute="media_title", show_unit=False,
               font="matrix-chunky8x", scroll=True, scroll_mode="bounce", scroll_speed=124, scroll_hold=550)],
        "media_player", "Mediaplayer", ["title"], {"state": "playing", "attributes": {"media_title": "NACHTZUG"}},
    ),
    "next-collection": _prepared_app(
        "Nächste Abfallabholung", "Zeigt die Abfallart und die Zeit bis zum nächsten Kalendertermin.",
        [_icon("calendar-icon", "calendar", 2, 2, size=12),
         _text("collection", (16, 0, 34, 8), attribute="tc002_calendar_summary", show_unit=False,
               scroll=True, scroll_mode="bounce", scroll_hold=600),
         _text("remaining", (16, 8, 34, 8), attribute="tc002_calendar_remaining", color=AMBER, font="matrix-chunky8x6")],
        "calendar", "Kalender für die Abfallabholung", ["collection", "remaining"],
        {"state": "off", "feeds": {"tc002_calendar_summary": {"value": "PAPIER"},
                                    "tc002_calendar_remaining": {"value": 2, "unit": "d"}}},
    ),
}
