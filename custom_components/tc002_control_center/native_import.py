"""Convert supported AWTRIX app JSON into an editable, unpublished document."""

import math
import re

from .model import FONT, FONTS, IDENTIFIER, InvalidLayout, normalize_document
from .templates import FORMAT, VERSION, prepare_file


def _hex(value, default):
    if type(value) is int and 0 <= value <= 0xFFFFFF:
        return f"#{value:06X}"
    if isinstance(value, list) and len(value) == 3 and all(type(n) is int and 0 <= n <= 255 for n in value):
        return "#" + "".join(f"{n:02X}" for n in value)
    if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", value):
        return (value if len(value) == 7 else "#" + "".join(char * 2 for char in value[1:])).upper()
    return default


def _text(raw, notes):
    if isinstance(raw, list) and all(isinstance(item, dict) and isinstance(item.get("text"), str) for item in raw):
        notes.add("Textabschnitte wurden zusammengeführt. Einzelne Abschnittsfarben bitte prüfen.")
        raw = "".join(item["text"] for item in raw)
    if not isinstance(raw, str):
        raise InvalidLayout("Der Text der App ist ungültig.")
    if len(raw) > 120:
        notes.add("Ein Text wurde auf 120 Zeichen gekürzt.")
    return raw[:120]


def _filled_rectangle(command, color):
    if (isinstance(command, list) and len(command) in (5, 6) and command[0] == "rectFill"
            and all(type(coordinate) is int for coordinate in command[1:5])):
        return command[1:5], _hex(command[5] if len(command) == 6 else None, color)
    return None


def _pixels(draw, box, color, name, notes):
    width, height = box[2:]
    pixels = [None] * (width * height)
    for command in draw if isinstance(draw, list) else []:
        if not isinstance(command, list) or not command:
            continue
        if rectangle := _filled_rectangle(command, color):
            (x, y, rect_width, rect_height), paint = rectangle
            left, right = max(0, x), min(width, x + rect_width)
            if left < right:
                row = [int(paint[1:], 16)] * (right - left)
                for row_index in range(max(0, y), min(height, y + rect_height)):
                    start = row_index * width + left
                    pixels[start:start + right - left] = row
            continue
        if command[0] == "pixel" and len(command) in (3, 4):
            coordinates, paint = command[1:3], command[3] if len(command) == 4 else None
        elif command[0] == "pixels" and len(command) >= 4 and len(command) % 2 == 0:
            coordinates, paint = command[2:], command[1]
        else:
            notes.add("Nicht unterstützte Zeichenbefehle brauchen eine manuelle Anpassung.")
            continue
        paint = int(_hex(paint, color)[1:], 16)
        for index in range(0, len(coordinates), 2):
            x, y = coordinates[index:index + 2]
            if type(x) is int and type(y) is int and 0 <= x < width and 0 <= y < height:
                pixels[y * width + x] = paint
    if len({value for value in pixels if value is not None}) > 255:
        notes.add("Eine Zeichnung mit mehr als 255 Farben braucht eine manuelle Anpassung.")
        return None
    return {"name": name, "width": width, "height": height, "pixels": pixels} if any(pixel is not None for pixel in pixels) else None


def prepare_native(payload, name, states):
    if not isinstance(payload, dict):
        raise InvalidLayout("Füge das AWTRIX-JSON einer einzelnen App ein.")
    if not isinstance(name, str) or not name.strip():
        name = payload.get("name") if isinstance(payload.get("name"), str) else "Importierte AWTRIX-App"
    name = name.strip()[:80] or "Importierte AWTRIX-App"
    notes = set()
    if "layout" in payload:
        layout = payload["layout"]
        if not isinstance(layout, dict) or layout.get("version", 1) != 1 or not isinstance(layout.get("regions"), list):
            raise InvalidLayout("Das AWTRIX-Layout muss Version 1 und eine Elementliste enthalten.")
        raw_regions = layout["regions"]
        background = _hex(layout.get("backgroundColor"), "#000000")
        ignored = layout.keys() - {"version", "regions", "backgroundColor"}
    else:
        background = _hex(payload.get("backgroundColor"), "#000000")
        raw_regions = []
        if "text" in payload:
            raw_regions.append(payload | {"box": [0, 0, 52, 14 if "progress" in payload else 16]})
        if type(payload.get("progress")) in (int, float) and 0 <= payload["progress"] <= 100:
            raw_regions.append({"box": [0, 14, 52, 2], "progress": payload["progress"],
                                "color": payload.get("progressColor"), "trackColor": payload.get("progressTrackColor")})
        if "draw" in payload:
            notes.add("Zeichnungen ohne Layout wurden vom 26 × 8-Raster übernommen.")
            raw_regions.append({"box": [0, 0, 26, 8], "draw": payload["draw"], "_double": True})
        ignored = payload.keys() - {"name", "text", "font", "align", "scroll", "color", "textColor", "progress",
                                    "progressColor", "progressTrackColor", "durationMs", "backgroundColor", "draw"}
        notes.add("Prüfe Position und Schriftgrösse in der 52 × 16-Vorschau.")
    if "layout" in payload:
        ignored |= payload.keys() - {"name", "durationMs", "layout"}
    if ignored:
        notes.add("Manuell prüfen: " + ", ".join(sorted(str(key)[:40] for key in ignored)[:12]) + ".")
    if len(raw_regions) > 16:
        notes.add("Übernommen werden bis zu 16 Elemente.")
    regions = []
    bindings = []
    ids = set()
    for index, row in enumerate(raw_regions[:16]):
        if not isinstance(row, dict):
            continue
        key = row.get("id")
        if not isinstance(key, str) or not IDENTIFIER.fullmatch(key) or key in ids:
            key = f"import-{index}"
            while key in ids:
                key += "_"
        ids.add(key)
        box = row.get("box")
        if not isinstance(box, list) or len(box) != 4 or any(type(value) is not int for value in box):
            notes.add("Ein Element mit ungültiger Position wurde ausgelassen.")
            continue
        x, y, width, height = box
        if not (0 <= x < 52 and 0 <= y < 16 and 1 <= width <= 52 - x and 1 <= height <= 16 - y):
            notes.add("Ein Element ausserhalb des Pixelrasters wurde ausgelassen.")
            continue
        color = _hex(row.get("textColor", row.get("color")), "#FFFFFF")
        region = {"id": key, "box": box, "color": color}
        if "text" in row:
            font, align, scroll = row.get("font"), row.get("align"), row.get("scroll", "loop")
            if not isinstance(font, str) or font not in FONTS:
                font = FONT
            if isinstance(scroll, dict):
                notes.add("Individuelle Lauftext-Einstellungen bitte prüfen.")
            regions.append(region | {"type": "text", "text": _text(row["text"], notes),
                                     "font": font, "align": align if align in ("start", "center", "end") else "center",
                                     "scroll": scroll not in (False, "static", "off")})
            bindings.append({"regions": [key], "replace_text": True})
        elif type(row.get("progress")) in (int, float) and 0 <= row["progress"] <= 100:
            regions.append(region | {"type": "bar", "fixed": round(row["progress"]),
                                     "track": _hex(row.get("trackColor"), "#202020")})
            bindings.append({"regions": [key]})
        elif isinstance(draw := row.get("draw"), list):
            imported_box = [value * 2 for value in box] if row.get("_double") else box
            rectangle = _filled_rectangle(draw[0], color) if len(draw) == 1 else None
            if rectangle and rectangle[0] == [0, 0, width, height]:
                regions.append(region | {"type": "line", "box": imported_box, "color": rectangle[1]})
            elif sum(item["type"] == "icon" for item in regions) < 4:
                bitmap = _pixels(draw, box, color, "AWTRIX-Zeichnung", notes)
                if bitmap:
                    regions.append(region | {"type": "icon", "bitmap": bitmap, "box": imported_box})
            else:
                notes.add("Es können höchstens vier Zeichnungen als Icons übernommen werden.")
        else:
            notes.add("Icons, statische Diagramme und weitere Effekte bitte im Editor ergänzen.")
        if "layout" in payload and row.keys() - {"id", "box", "color", "textColor", "text", "font",
                                                 "align", "scroll", "progress", "trackColor", "draw"}:
            notes.add("Prüfe zusätzliche Layout-Einstellungen wie vertikale Ausrichtung und Effekte.")
    if not regions:
        raise InvalidLayout("Das JSON enthält keinen unterstützten Text, Fortschrittsbalken oder Zeichenbefehl.")
    duration_ms = payload.get("durationMs")
    duration = math.ceil(duration_ms / 1000) if type(duration_ms) in (int, float) and 0 < duration_ms <= 3600000 else 0
    document = normalize_document({"name": name, "background": background, "duration": duration, "regions": regions})
    file = {"format": FORMAT, "version": VERSION, "kind": "app", "document": document, "bindings": bindings}
    return prepare_file(file, states) | {"notes": sorted(notes)}
