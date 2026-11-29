"""Designed 52 × 16 layouts and their gallery sample values."""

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
MINT = "#86EBD2"
AMBER = "#FFD394"
SKY = "#A8DBFF"
LILAC = "#D6BBFF"
RED = "#FF7883"
TRACK = "#272B38"

# Each motif is drawn at its original six-pixel size. The second colour adds detail
# without relying on a resizer or a network catalog.
MOTIFS = {
    "air": ("Luft", MINT, SKY, ("..++..", "++..+.", "..####", "##....", "..++..", "++..+.")),
    "temperature": ("Thermometer", AMBER, RED, ("..##..", "..#+..", "..#+..", "..#+..", ".#++#.", "..##..")),
    "water": ("Wassertropfen", SKY, "#559CFF", ("..#...", "..##..", ".###+.", ".#++#.", ".##+#.", "..##..")),
    "sun": ("Sonne", AMBER, "#FFAA42", ("#....#", "..++..", ".++++.", ".++++.", "..++..", "#....#")),
    "battery": ("Akku", MINT, SKY, ("......", "#####.", "#+++#.", "#+++##", "#+++#.", "#####.")),
    "bolt": ("Blitz", AMBER, "#FFAA42", ("...##.", "..##..", ".###..", "..###.", "..+#..", ".++...")),
    "rain": ("Regen", SKY, LILAC, ("..##..", ".####.", "######", "..+..+", ".+..+.", "+..+..")),
    "moon": ("Mondsichel", LILAC, SKY, ("..##..", ".##.+.", "##....", "##..#.", ".####.", "..##..")),
    "wifi": ("WLAN", LILAC, SKY, (".####.", "#....#", "..##..", ".#..#.", "......", "..++..")),
    "focus": ("Fokus", MINT, WHITE, (".####.", "#....#", "#.++.#", "#.++.#", "#....#", ".####.")),
    "home": ("Haus", AMBER, LILAC, ("..##..", ".####.", "##++##", ".#++#.", ".#+.#.", ".####.")),
    "bath": ("Bad", SKY, MINT, (".#....", ".##...", ".#..+.", "######", ".####.", "..#.#.")),
    "bed": ("Schlafzimmer", LILAC, SKY, ("#.....", "#++...", "######", "#++++#", "######", "#....#")),
    "door": ("Tür", AMBER, LILAC, (".####.", ".#++#.", ".#++#.", ".#+##.", ".#++#.", ".####.")),
    "motion": ("Bewegung", SKY, MINT, ("..##..", "...#..", ".###.+", "..##..", ".#..#.", "#....#")),
    "lock": ("Schloss", LILAC, SKY, ("..##..", ".#..#.", ".####.", ".#++#.", ".#++#.", ".####.")),
    "bulb": ("Licht", AMBER, WHITE, ("..++..", ".+##+.", ".+##+.", "..##..", "..++..", "..##..")),
    "flow": ("Durchfluss", SKY, MINT, ("....#.", ".....#", "######", "++++++", ".....+", "....+.")),
    "levels": ("Skala", SKY, MINT, (".....+", "...#.+", "...#.+", ".+.#.+", ".+.#.+", ".+.#.+")),
    "square": ("Quadrat", MINT, SKY, (".####.", "#++++#", "#+..+#", "#+..+#", "#++++#", ".####.")),
    "circle": ("Kreis", SKY, LILAC, ("..##..", ".#++#.", "#+..+#", "#+..+#", ".#++#.", "..##..")),
    "diamond": ("Raute", AMBER, RED, ("..##..", ".#++#.", "#+..+#", "#+..+#", ".#++#.", "..##..")),
}


def _icon(key, motif, x=23, y=0, **style):
    name, main, accent, rows = MOTIFS[motif]
    colors = {"#": int(main[1:], 16), "+": int(accent[1:], 16), ".": None}
    bitmap = {"name": name, "width": 6, "height": 6, "pixels": [colors[pixel] for row in rows for pixel in row]}
    return {"id": key, "type": "icon", "box": [x, y, 6, 6], "bitmap": bitmap, "icon_size": 6, **style}


def _text(key, box, *, caption="", color=WHITE, font="matrix-chunky8", decimals=0, show_unit=True, **style):
    return {"id": key, "type": "text", "box": list(box), "text": caption, "color": color, "font": font,
            "scroll": False, "decimals": decimals, "show_unit": show_unit, "unit_space": False, **style}


def _gradient(*points):
    return {"enabled": True, "stops": [{"value": value, "color": color} for value, color in points]}


AIR = _gradient((400, MINT), (800, AMBER), (1200, RED))
TEMP = _gradient((14, SKY), (21, MINT), (28, AMBER))
HUMIDITY = _gradient((30, AMBER), (50, MINT), (75, SKY))
BATTERY = _gradient((15, RED), (50, AMBER), (90, MINT))
SOLAR = _gradient((0, LILAC), (600, AMBER), (1400, "#FFF16B"))
LOAD = _gradient((0, MINT), (500, AMBER), (1000, RED))
WATER = _gradient((0, MINT), (4, SKY), (10, LILAC))
RAIN = _gradient((0, MINT), (1.5, SKY), (4.5, LILAC))
LIGHT = _gradient((0, SKY), (500, MINT), (2500, AMBER))
SIGNAL = _gradient((-90, RED), (-70, AMBER), (-48, MINT))
LEVEL_A = _gradient((0, SKY), (50, LILAC), (100, AMBER))
LEVEL_B = _gradient((0, SKY), (50, MINT), (100, "#FFF16B"))


def _bar(key, box, minimum, maximum, gradient):
    return {"id": key, "type": "bar", "box": list(box), "min": minimum, "max": maximum,
            "track": TRACK, "gradient": gradient}


def _chart(gradient, minimum, maximum, *, window=60, kind="line"):
    return {"id": "history", "type": "chart", "box": [3, 10, 46, 6], "window": window, "chart_type": kind,
            "gradient": gradient, "bar_width": 2, "bar_gap": 1,
            **({"scale": "fixed", "min": minimum, "max": maximum} if minimum is not None else {})}


def _binding(regions, device_class, unit, state, values=(), *, label=None):
    binding = {"regions": regions.split(), "source": "", "device_class": device_class, "unit": unit}
    if label:
        binding["label"] = label
    example = {"state": state}
    if values:
        example["values"] = list(values)
    return binding, example


def _design(name, description, regions, *inputs, category="values"):
    return {"document": {"name": name, "background": COLORS["black"], "regions": regions},
            "description": description, "category": category, "bindings": [binding for binding, _ in inputs],
            "examples": [example for _, example in inputs]}


def _cells(*cells):
    columns = ((0, 25), (27, 25)) if len(cells) == 2 else ((0, 17), (18, 16), (35, 17))
    regions = []
    for (key, motif, style), (x, width) in zip(cells, columns, strict=True):
        regions.extend((_icon(f"{key}-icon", motif, round(x + (width - 6) / 2)),
                        _text(key, (x, 8, width, 8), **style)))
    return regions


def _dual_bars(*cells):
    regions = []
    for (key, motif, limits, gradient, style), x in zip(cells, (0, 27), strict=True):
        regions.extend((
            _icon(f"{key}-icon", motif, round(x + 9.5)),
            _text(key, (x, 6, 25, 7), font="matrix-chunky6", gradient=gradient, **style),
            _bar(f"{key}-scale", (x + 2, 14, 21, 2), *limits, gradient),
        ))
    return regions


def _rows(*rows):
    regions = []
    for (key, motif, style), y in zip(rows, (0, 9), strict=True):
        regions.extend((_icon(f"{key}-icon", motif, 4, y), _text(key, (13, y, 36, 7), **style)))
    return regions


def _reading(motif, *, height=16, **style):
    return [_icon("symbol", motif, 3, (height - 6) // 2), _text("reading", (11, 0, 40, height), **style)]


def _history(motif, gradient, minimum, maximum, *, decimals=0, window=60, kind="line"):
    return [*_reading(motif, height=9, decimals=decimals, gradient=gradient),
            _chart(gradient, minimum, maximum, window=window, kind=kind)]


def _trio(motif, first, second, third):
    return [_icon(f"{first[0]}-icon", motif, 4),
            _text(first[0], (12, 0, 37, 8), **first[1]),
            _text(second[0], (0, 9, 25, 7), **second[1]),
            _text(third[0], (27, 9, 25, 7), **third[1])]


def _state(key, motif, on, off, *, box=(11, 0, 40, 16), icon=(3, 5), attention=True):
    on_color, off_color = (RED, MINT) if attention else (MINT, LILAC)
    return [
        _icon(f"{key}-icon", motif, *icon, rules=[{"operator": "equals", "threshold": "on", "effects": {"tint": on_color}}]),
        _text(key, box, show_unit=False, rules=[
            {"operator": "equals", "threshold": "on", "effects": {"text": on, "color": on_color}},
            {"operator": "equals", "threshold": "off", "effects": {"text": off, "color": off_color}},
        ]),
    ]


def _charging_icon():
    idle = _icon("charge", "battery", 3, 5)
    bitmap = idle["bitmap"]
    frames = []
    for count in (1, 2, 3):
        pixels = [color if row not in (2, 3, 4) or column not in (1, 2, 3) or column <= count else None
                  for index, color in enumerate(bitmap["pixels"]) for row, column in (divmod(index, 6),)]
        frames.append({"pixels": pixels, "delay_ms": 480})
    return idle | {"rules": [{"entity": "", "operator": "equals", "threshold": "on",
                             "effects": {"bitmap": bitmap | {"name": "Akku lädt", "frames": frames}}}]}


DESIGNED_TEMPLATES = {
    "aurora-air": _design("CO₂ nach Luftqualität", "Luftsymbol und Schriftfarbe von Mint bis Rot.", _reading("air", gradient=AIR),
        _binding("reading", "carbon_dioxide", "ppm", "1085", label="CO₂")),
    "co2-bar": _design("CO₂ mit Luftskala", "CO₂-Farbe und Balken bis 1200 ppm.", [
        *_reading("air", height=11, gradient=AIR), _bar("bar", (3, 13, 46, 3), 400, 1200, AIR),
    ], _binding("reading bar", "carbon_dioxide", "ppm", "925", label="CO₂")),
    "thermal-band": _design("Temperatur mit Wärmeskala", "Thermometer, Messwert und Farbskala von kühl bis warm.", [
        *_reading("temperature", height=11, decimals=1, gradient=TEMP), _bar("ramp", (3, 13, 46, 3), 14, 28, TEMP),
    ], _binding("reading ramp", "temperature", "", "25.3", label="Temperatur")),
    "humidity-icon": _design("Luftfeuchte mit Tropfen", "Die Schriftfarbe folgt der Luftfeuchte.", _reading("water", gradient=HUMIDITY),
        _binding("reading", "humidity", "%", "54", label="Luftfeuchte")),
    "battery-icon": _design("Akku mit Ladeskala", "Prozentwert und farbiger Balken für die Akkuladung.", [
        *_reading("battery", height=11, gradient=BATTERY), _bar("bar", (3, 13, 46, 3), 0, 100, BATTERY),
    ], _binding("reading bar", "battery", "%", "78", label="Akkustand")),
    "battery-neon": _design("Akku lädt", "Das mehrfarbige Batteriesymbol bewegt sich bei aktivem Ladesensor.", [
        _charging_icon(), _text("reading", (11, 0, 40, 16), gradient=BATTERY),
    ], _binding("reading", "battery", "%", "84", label="Akkustand"),
       _binding("charge:0", "battery_charging", "", "on", label="Ladesensor")),
    "solar-arc": _design("Solarleistung im Verlauf", "Sonnensymbol und farbige Leistungskurve über sechs Stunden.",
        _history("sun", SOLAR, 0, 1450, window=360),
        _binding("reading history", "power", "W", "1120",
                 (55, 100, 180, 320, 480, 730, 865, 1030, 1280, 1420, 1350, 1120), label="Solarleistung"), category="charts"),
    "energy-bars": _design("Verbrauch als Balkendiagramm", "Farbige Balken für Stromspitzen in der letzten Stunde.",
        _history("bolt", LOAD, 0, 1000, kind="bar"),
        _binding("reading history", "power", "W", "765",
                 (130, 420, 250, 660, 320, 590, 400, 870, 620, 970, 520, 765), label="Stromverbrauch"), category="charts"),
    "rain-window": _design("Regenintensität im Verlauf", "Regenwolke und Kurve von schwachem bis starkem Regen.",
        _history("rain", RAIN, 0, 4.5, decimals=1),
        _binding("reading history", "precipitation_intensity", "mm/h", "2.8",
                 (0, 0, .15, .3, 1.1, 2.1, 3.9, 3.4, 1.6, 1.3, 2.45, 2.8), label="Regenintensität"), category="charts"),
    "hydro-meter": _design("Wasserdurchfluss im Verlauf", "Durchfluss mit einem Verlauf von Mint über Blau bis Violett.",
        _history("flow", WATER, 0, 13, decimals=1),
        _binding("reading history", "volume_flow_rate", "L/min", "8.4",
                 (0, 1, 2.5, 6, 10, 5, 3.5, 2, 5, 8.2, 11, 9.5, 8.4), label="Wasserdurchfluss"), category="charts"),
    "signal-wave": _design("WLAN-Signal im Verlauf", "Farbige Signalstärke und Kurve der letzten Stunde.",
        _history("wifi", SIGNAL, -90, -40),
        _binding("reading history", "signal_strength", "dBm", "-58",
                 (-85, -79, -69, -79, -67, -59, -63, -55, -51, -47, -55, -58), label="Signalstärke"), category="charts"),
    "air-history": _design("CO₂ im Verlauf", "Luftqualität und Farbschwellen in einem Stundenverlauf.",
        _history("air", AIR, 400, 1400, kind="bar"),
        _binding("reading history", "carbon_dioxide", "ppm", "850",
                 (450, 600, 730, 850, 1050, 1290, 1020, 980, 720, 840, 890, 850), label="CO₂"), category="charts"),
    "temperature-history": _design("Temperatur im Verlauf", "Stundenverlauf mit demselben Farbverlauf wie der Messwert.",
        _history("temperature", TEMP, 14, 28, decimals=1),
        _binding("reading history", "temperature", "", "22.4",
                 (17, 18, 19, 19, 21, 23, 24, 26, 24, 23, 22.4), label="Temperatur"), category="charts"),
    "plant-moisture": _design("Pflanzenfeuchte", "Bodenfeuchte mit Farbstufen und einem Balken.", [
        *_reading("water", height=11, gradient=BATTERY), _bar("bar", (3, 13, 46, 3), 0, 100, BATTERY),
    ], _binding("reading bar", "moisture", "%", "42", label="Bodenfeuchte")),
    "climate-duet": _design("Raumklima", "Temperatur und Luftfeuchte mit eigenen Icons und Farbverläufen.",
        _cells(("temperature", "temperature", {"decimals": 1, "gradient": TEMP}), ("humidity", "water", {"gradient": HUMIDITY})),
        _binding("temperature", "temperature", "", "22.4", label="Temperatur"),
        _binding("humidity", "humidity", "%", "63", label="Luftfeuchte")),
    "energy-dual": _design("Solar und Akku", "Sonne und Akku über Solarleistung und Ladestand.",
        _cells(("power", "sun", {"gradient": SOLAR}), ("battery-value", "battery", {"gradient": BATTERY})),
        _binding("power", "power", "W", "846", label="Solarleistung"),
        _binding("battery-value", "battery", "%", "79", label="Akkustand")),
    "temperature-zones": _design("Drinnen und draussen", "Zwei lange Temperaturwerte mit Haus- und Wettersymbol.",
        _rows(("indoor", "home", {"decimals": 1, "gradient": TEMP}), ("outdoor", "sun", {"decimals": 1, "gradient": TEMP})),
        _binding("indoor", "temperature", "", "22.6", label="Temperatur drinnen"),
        _binding("outdoor", "temperature", "", "-4.8", label="Temperatur draussen")),
    "power-compare": _design("Solar und Stromverbrauch", "Sonne und Blitz über zwei Wattwerten.",
        _cells(("solar", "sun", {"gradient": SOLAR}), ("load", "bolt", {"gradient": LOAD})),
        _binding("solar", "power", "W", "1248", label="Solarleistung"),
        _binding("load", "power", "W", "860", label="Stromverbrauch")),
    "light-humidity": _design("Licht und Luftfeuchte", "Helligkeit und Feuchte mit Glühbirne und Tropfen.",
        _cells(("lux", "bulb", {"show_unit": False, "gradient": LIGHT}), ("humidity", "water", {"gradient": HUMIDITY})),
        _binding("lux", "illuminance", "lx", "1840", label="Beleuchtungsstärke in Lux"),
        _binding("humidity", "humidity", "%", "57", label="Luftfeuchte")),
    "energy-meter": _design("Leistung und Zählerstand", "Momentanleistung und Zählerstand in zwei Zeilen.",
        _rows(("power", "bolt", {"gradient": LOAD}), ("total", "levels", {"decimals": 1, "show_unit": False})),
        _binding("power", "power", "W", "678", label="Momentanleistung"),
        _binding("total", "energy", "kWh", "4621.8", label="Zählerstand in kWh")),
    "dual-bars": _design("Zwei Vergleichsbalken", "Zwei farbige Skalen für frei wählbare Prozentwerte.", [
        _icon("a-icon", "square", 9), _icon("b-icon", "circle", 37),
        _text("a", (0, 6, 25, 7), show_unit=False, gradient=LEVEL_A),
        _text("b", (27, 6, 25, 7), show_unit=False, gradient=LEVEL_B),
        _bar("a-scale", (2, 14, 21, 2), 0, 100, LEVEL_A), _bar("b-scale", (29, 14, 21, 2), 0, 100, LEVEL_B),
    ], _binding("a a-scale", "", "", "78", label="Wert A"), _binding("b b-scale", "", "", "46", label="Wert B")),
    "climate-dual-bars": _design("Raumklima mit zwei Balken", "Temperatur und Luftfeuchte mit eigenen Farbskalen.",
        _dual_bars(("temperature", "temperature", (14, 28), TEMP, {"decimals": 1}),
                   ("humidity", "water", (0, 100), HUMIDITY, {})),
        _binding("temperature temperature-scale", "temperature", "", "23.8", label="Temperatur"),
        _binding("humidity humidity-scale", "humidity", "%", "64", label="Luftfeuchte")),
    "air-humidity-bars": _design("CO₂ und Luftfeuchte mit Balken", "Zwei Skalen für CO₂ in ppm und Luftfeuchte in Prozent.",
        _dual_bars(("co2", "air", (400, 1200), AIR, {"show_unit": False}),
                   ("humidity", "water", (0, 100), HUMIDITY, {})),
        _binding("co2 co2-scale", "carbon_dioxide", "ppm", "1085", label="CO₂ in ppm"),
        _binding("humidity humidity-scale", "humidity", "%", "61", label="Luftfeuchte")),
    "solar-battery-bars": _design("Solar und Akku mit Balken", "Sonne und Akku mit je einem farbigen Balken für Leistung und Ladestand.",
        _dual_bars(("solar", "sun", (0, 1400), SOLAR, {}), ("battery", "battery", (0, 100), BATTERY, {})),
        _binding("solar solar-scale", "power", "W", "1120", label="Solarleistung"),
        _binding("battery battery-scale", "battery", "%", "76", label="Akkustand")),
    "solar-load-bars": _design("Solar und Verbrauch mit Balken", "Zwei farbige Balken für Solarleistung und Stromverbrauch.",
        _dual_bars(("solar", "sun", (0, 1400), SOLAR, {}), ("load", "bolt", (0, 1000), LOAD, {})),
        _binding("solar solar-scale", "power", "W", "1250", label="Solarleistung"),
        _binding("load load-scale", "power", "W", "684", label="Stromverbrauch")),
    "air-trio": _design("CO₂, Temperatur und Luftfeuchte", "CO₂ mit Luftsymbol über zwei gleich breiten Detailwerten.",
        _trio("air", ("co2", {"gradient": AIR}), ("temperature", {"decimals": 1, "gradient": TEMP}),
              ("humidity", {"gradient": HUMIDITY})),
        _binding("co2", "carbon_dioxide", "ppm", "1085", label="CO₂"),
        _binding("temperature", "temperature", "", "22.4", label="Temperatur"),
        _binding("humidity", "humidity", "%", "63", label="Luftfeuchte")),
    "energy-trio": _design("Solar, Verbrauch und Akku", "Solarleistung mit Sonne über Verbrauch und Akkustand.",
        _trio("sun", ("solar", {"gradient": SOLAR}), ("load", {"gradient": LOAD}), ("battery", {"gradient": BATTERY})),
        _binding("solar", "power", "W", "1270", label="Solarleistung"),
        _binding("load", "power", "W", "863", label="Stromverbrauch"),
        _binding("battery", "battery", "%", "84", label="Akkustand")),
    "weather-trio": _design("Temperatur, Feuchte und Regen", "Drei Wetterwerte mit Thermometer, Tropfen und Regenwolke.",
        _cells(("temperature", "temperature", {"unit_source": "custom", "unit_text": "°", "gradient": TEMP, "font": "matrix-chunky6"}),
               ("humidity", "water", {"gradient": HUMIDITY, "font": "matrix-chunky6"}),
               ("rain", "rain", {"decimals": 1, "show_unit": False, "gradient": RAIN, "font": "matrix-chunky6"})),
        _binding("temperature", "temperature", "", "-3", label="Aussentemperatur"),
        _binding("humidity", "humidity", "%", "86", label="Luftfeuchte"),
        _binding("rain", "precipitation", "mm", "12.4", label="Regenmenge in Millimetern")),
    "comfort-zones": _design("Drei Raumtemperaturen", "Wohnzimmer, Bad und Schlafzimmer mit eigenen Raumsymbolen.",
        _cells(*[(key, motif, {"decimals": 1, "show_unit": False, "gradient": TEMP, "font": "matrix-chunky6"})
                 for key, motif in (("living", "home"), ("bath", "bath"), ("sleep", "bed"))]),
        _binding("living", "temperature", "", "22.6", label="Wohnzimmer"),
        _binding("bath", "temperature", "", "23.2", label="Bad"),
        _binding("sleep", "temperature", "", "19.3", label="Schlafzimmer")),
    "triple-values": _design("Drei freie Werte", "Drei gleich breite Werte mit Quadrat, Kreis und Raute.",
        _cells(*[(key, motif, {"show_unit": False, "font": "matrix-chunky6"})
                 for key, motif in (("main", "square"), ("second", "circle"), ("third", "diamond"))]),
        _binding("main", "", "", "1486", label="Wert A"), _binding("second", "", "", "128", label="Wert B"),
        _binding("third", "", "", "72", label="Wert C")),
    "door-state": _design("Tür offen oder zu", "OFFEN in Rot und ZU in Mint, passend zum Türkontakt.",
        _state("status", "door", "OFFEN", "ZU"),
        _binding("status status-icon", "door", "", "on", label="Türkontakt"), category="states"),
    "motion-state": _design("Bewegung im Raum", "Text und Symbol wechseln mit dem Bewegungsmelder.",
        _state("status", "motion", "BEWEGUNG", "RUHIG", attention=False),
        _binding("status status-icon", "motion", "", "on", label="Bewegungsmelder"), category="states"),
    "light-state": _design("Licht an oder aus", "Lichtsymbol und kurze Zustandsanzeige.",
        _state("status", "bulb", "AN", "AUS", attention=False),
        _binding("status status-icon", "", "", "on", label="Licht oder Schalter"), category="states"),
    "home-duo": _design("Tür und Bewegung", "Zwei Sensorzustände nebeneinander mit passenden Icons.", [
        *_state("door", "door", "AUF", "ZU", box=(0, 8, 25, 8), icon=(9, 0)),
        *_state("motion", "motion", "AKTIV", "RUHIG", box=(27, 8, 25, 8), icon=(37, 0), attention=False),
    ], _binding("door door-icon", "door", "", "off", label="Türkontakt"),
       _binding("motion motion-icon", "motion", "", "on", label="Bewegungsmelder"), category="states"),
    "moon-quiet": _design("Ruhezeit", "Mondsichel und zentrierter Text.", [
        _icon("symbol", "moon"), _text("title", (0, 8, 52, 8), caption="RUHE"),
    ], category="states"),
    "focus-pixel": _design("Fokus", "Fokussymbol und kurzer Hinweis.", [
        _icon("symbol", "focus"), _text("title", (0, 8, 52, 8), caption="FOKUS"),
    ], category="states"),
}


BASIC_TEMPLATES = {
    "large-reading": _design("Ein grosser Messwert", "Ein Wert in grosser Chunky-Schrift.", [
        _text("reading", (0, 0, 52, 16), font="chunky-display-10", decimals=1),
    ], _binding("reading", "", "", "24.2", label="Messwert"), category="basics"),
    "reading-history": _design("Freier Messwert mit Verlauf", "Anpassbare Skala für einen beliebigen Sensor.",
        _history("levels", LEVEL_A, None, None),
        _binding("reading history", "", "", "42", (12, 18, 15, 28, 35, 32, 49, 50, 42), label="Messwert"), category="basics"),
    "room-climate": _design("Zwei freie Messwerte", "Zwei gleich breite Spalten mit frei wählbaren Quellen.", [
        *_cells(("temperature", "square", {"decimals": 1}), ("humidity", "circle", {})),
    ], _binding("temperature", "", "", "22.4", label="Linker Messwert"),
       _binding("humidity", "", "", "54", label="Rechter Messwert"), category="basics"),
    "chunky-large": _design("Grosse Ziffern", "Eine Zahl ohne Einheit in vierzehn Pixel hoher Schrift.", [
        _text("reading", (0, 0, 52, 16), font="chunky-display-14", show_unit=False),
    ], _binding("reading", "", "", "925", label="Messwert"), category="basics"),
}
