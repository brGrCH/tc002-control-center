"""Portable bitmap icons for pixel layouts."""

from base64 import b64encode
from collections import defaultdict
import re
from struct import pack

ICON_KEY = re.compile(r"icon-[0-9a-f]{24}")
CATALOG_ID = re.compile(r"(?:mdi|material-symbols|tabler|ph|fluent-emoji-flat|fluent-emoji|noto):[a-z0-9-]{1,96}")
ICON_SIZES = (6, 8, 12)
MAX_LIBRARY_ICONS = 100
MAX_ICON_FRAMES = 16


def _pixels(pixels, width, height, *, allow_transparent=False):
    if (not isinstance(pixels, list) or len(pixels) != width * height or
            any(pixel is not None and (type(pixel) is not int or not 0 <= pixel <= 0xFFFFFF) for pixel in pixels)):
        raise ValueError("Die Pixel des Icons sind ungültig.")
    colors = {pixel for pixel in pixels if pixel is not None}
    if len(colors) > 255:
        raise ValueError("Ein Icon kann bis zu 255 sichtbare Farben enthalten.")
    if not colors and not allow_transparent:
        raise ValueError("Das Icon enthält keine sichtbaren Pixel.")
    return list(pixels)


def _image(raw, max_width, max_height):
    if not isinstance(raw, dict):
        raise ValueError("Das Icon-Bild ist ungültig.")
    width, height = raw.get("width"), raw.get("height")
    if type(width) is not int or type(height) is not int or not 1 <= width <= max_width or not 1 <= height <= max_height:
        raise ValueError(f"Das Icon-Bild passt auf höchstens {max_width} × {max_height} Pixel.")
    image = {"width": width, "height": height, "pixels": _pixels(raw.get("pixels"), width, height)}
    if "frames" in raw:
        frames = raw["frames"]
        if not isinstance(frames, list) or not 2 <= len(frames) <= MAX_ICON_FRAMES:
            raise ValueError(f"Eine Animation braucht 2 bis {MAX_ICON_FRAMES} Bilder.")
        image["frames"] = []
        for frame in frames:
            delay = frame.get("delay_ms") if isinstance(frame, dict) else None
            if type(delay) is not int or not 40 <= delay <= 2000 or delay % 10:
                raise ValueError("Die Bilddauer einer Animation muss in 10-ms-Schritten zwischen 40 und 2000 ms liegen.")
            image["frames"].append({"pixels": _pixels(frame.get("pixels"), width, height,
                                                       allow_transparent=True), "delay_ms": delay})
    return image


def normalize_bitmap(raw):
    if not isinstance(raw, dict):
        raise ValueError("Wähle ein Icon aus der Bibliothek oder importiere eine Bilddatei.")
    name, source = raw.get("name"), raw.get("source", "")
    if not isinstance(name, str) or not name.strip() or len(name) > 80:
        raise ValueError("Das Icon braucht einen Namen mit höchstens 80 Zeichen.")
    if not isinstance(source, str) or (source and not CATALOG_ID.fullmatch(source)):
        raise ValueError("Die Quelle des Icons ist ungültig.")
    bitmap = {"name": name.strip(), **_image(raw, 52, 16), "source": source}
    if "variants" in raw:
        variants = raw["variants"]
        if not isinstance(variants, dict) or any(key not in {"6", "8", "12"} for key in variants):
            raise ValueError("Die festen Icon-Grössen sind ungültig.")
        if variants:
            bitmap["variants"] = {key: _image(value, int(key), int(key)) for key, value in variants.items()}
    for variant in bitmap.get("variants", {}).values():
        if ("frames" in variant) != ("frames" in bitmap):
            raise ValueError("Jede Grösse eines animierten Icons braucht eigene Animationsbilder.")
    return bitmap


def _fit(width, height, box_width, box_height):
    if width * box_height >= height * box_width:
        return box_width, max(1, height * box_width // width)
    return max(1, width * box_height // height), box_height


def _offset(spare, alignment):
    return 0 if alignment == "start" else spare if alignment == "end" else spare // 2


def _geometry(bitmap, box_width, box_height, size, align, valign):
    width, height = bitmap["width"], bitmap["height"]
    fitted_width, fitted_height = _fit(width, height, size or box_width, size or box_height)
    left = _offset(box_width - fitted_width, align)
    top = _offset(box_height - fitted_height, valign)
    columns = range(max(0, left), min(box_width, left + fitted_width))
    rows = range(max(0, top), min(box_height, top + fitted_height))
    return columns, rows, left, top, fitted_width, fitted_height


def _sample_pixels(bitmap, geometry, source, size):
    columns, rows, left, top, fitted_width, fitted_height = geometry
    width, height = bitmap["width"], bitmap["height"]
    shrink = size and (fitted_width < width or fitted_height < height)
    for y in rows:
        for x in columns:
            local_x, local_y = x - left, y - top
            if not shrink:
                source_x = (2 * local_x + 1) * width // (2 * fitted_width)
                source_y = (2 * local_y + 1) * height // (2 * fitted_height)
                yield x, y, source[source_y * width + source_x]
                continue
            # Keep narrow features when shrinking, using the dominant original visible colour.
            x1, x2 = local_x * width, (local_x + 1) * width
            y1, y2 = local_y * height, (local_y + 1) * height
            weights = defaultdict(int)
            for sy in range(y1 // fitted_height, (y2 - 1) // fitted_height + 1):
                overlap_y = min(y2, (sy + 1) * fitted_height) - max(y1, sy * fitted_height)
                for sx in range(x1 // fitted_width, (x2 - 1) // fitted_width + 1):
                    color = source[sy * width + sx]
                    if color is not None:
                        overlap_x = min(x2, (sx + 1) * fitted_width) - max(x1, sx * fitted_width)
                        weights[color] += overlap_x * overlap_y
            yield x, y, max(weights, key=weights.get) if sum(weights.values()) * 10 >= 3 * width * height else None


def icon_draw_commands(bitmap, box_width, box_height, *, tint=None, size=0, align="center", valign="center"):
    """Draw only visible pixels so lower regions show through the icon."""
    bitmap = bitmap.get("variants", {}).get(str(size), bitmap)
    geometry = _geometry(bitmap, box_width, box_height, size, align, valign)
    positions = defaultdict(list)
    tint = int(tint[1:], 16) if tint is not None else None
    for x, y, color in _sample_pixels(bitmap, geometry, bitmap["pixels"], size):
        if color is not None:
            positions[color if tint is None else tint].extend((x, y))
    return [["pixels", f"#{color:06X}", *coordinates] for color, coordinates in positions.items()]


def _gif_blocks(indices, bits):
    """Encode GIF LZW, growing the code width as the decoder's table fills."""
    clear = 1 << bits
    data = bytearray()
    accumulator = used = 0
    width = bits + 1

    def emit(code):
        nonlocal accumulator, used
        accumulator |= code << used
        used += width
        while used >= 8:
            data.append(accumulator & 255)
            accumulator >>= 8
            used -= 8

    table = {}
    next_code = clear + 2
    emit(clear)
    source = iter(indices)
    prefix = next(source)
    for pixel in source:
        key = (prefix, pixel)
        if key in table:
            prefix = table[key]
            continue
        emit(prefix)
        if next_code == 4096:
            emit(clear)
            table.clear()
            next_code, width = clear + 2, bits + 1
        else:
            if next_code == 1 << width:
                width += 1
            table[key] = next_code
            next_code += 1
        prefix = pixel
    emit(prefix)
    if next_code == 1 << width and width < 12:
        width += 1
    emit(clear + 1)
    if used:
        data.append(accumulator)
    return b"".join(bytes([len(block)]) + block for start in range(0, len(data), 255)
                    if (block := data[start:start + 255])) + b"\0"


def gif_data_url(width, height, frames):
    """Create a transparent looping GIF from pixel buffers and frame durations."""
    gif = bytearray(b"GIF89a" + pack("<HHBBB", width, height, 0x80, 0, 0) + bytes(6))
    gif.extend(b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00")
    for pixels, delay_ms in frames:
        palette = {color: index for index, color in enumerate(
            [None, *sorted({pixel for pixel in pixels if pixel is not None})])}
        bits = max(1, (len(palette) - 1).bit_length())
        code_bits = max(2, bits)
        gif.extend(b"\x21\xf9\x04\x09" + pack("<H", delay_ms // 10) + b"\0\0")
        gif.extend(b"\x2c" + pack("<HHHHB", 0, 0, width, height, 0x80 | (bits - 1)))
        gif.extend(b"".join((color or 0).to_bytes(3, "big") for color in palette))
        gif.extend(bytes(3 * ((1 << bits) - len(palette))))
        gif.extend(bytes([code_bits]))
        gif.extend(_gif_blocks([palette[pixel] for pixel in pixels], code_bits))
    gif.append(0x3B)
    return "data:image/gif;base64," + b64encode(gif).decode()


def animated_icon(bitmap, box, *, tint=None, size=0, align="center", valign="center", animation=None):
    """Create a looping GIF in the visible part of the element."""
    image = bitmap.get("variants", {}).get(str(size), bitmap)
    x, y, box_width, box_height = box
    geometry = _geometry(image, box_width, box_height, size, align, valign)
    columns, rows = geometry[:2]
    width, height = len(columns), len(rows)
    tint = int(tint[1:], 16) if tint is not None else None

    def sample(source):
        return [pixel if pixel is None or tint is None else tint
                for _, _, pixel in _sample_pixels(image, geometry, source, size)]

    frames = effect_frames(sample(image["pixels"]), animation) if animation else (
        (sample(frame["pixels"]), frame["delay_ms"]) for frame in image["frames"])
    return [x + columns.start, y + rows.start, width, height], gif_data_url(width, height, frames)


def effect_frames(pixels, animation):
    alternate = int(animation["color"][1:], 16) if animation["mode"] == "color" else None
    delay = animation["period"] // 2
    return [(pixels, delay), ([alternate if pixel is not None else None for pixel in pixels], delay)]
