"""Rasterize TC002 fonts for large styles and transparent text animations."""

from .raster_font_data import PIXEL_GLYPHS

RASTER_FONTS = {
    "chunky-display-10": "matrix-chunky6",
    "chunky-display-12": "matrix-chunky6x",
    "chunky-display-14": "matrix-chunky8",
    "chunky-display-16": "matrix-chunky8x",
}
# The fallbacks preserve height where possible before moving to smaller glyphs.
FIT_FONTS = (
    "chunky-display-16", "chunky-display-14", "chunky-display-12", "chunky-display-10",
    "matrix-chunky8x6", "matrix-light8x6", "matrix-chunky8x", "matrix-light8x",
    "matrix-chunky8", "matrix-light8", "large", "matrix-chunky6x", "matrix-light6x",
    "matrix-chunky6", "matrix-light6", "small",
)


def _glyphs(value, font):
    scale = 2 if font in RASTER_FONTS else 1
    source = PIXEL_GLYPHS[RASTER_FONTS.get(font, font)]
    advance = 0
    glyphs = []
    for character in value:
        step, x, y, glyph_width, *rows = source.get(ord(character), source[63])
        if glyph_width:
            glyphs.append((advance + x, y, glyph_width, rows))
        advance += step
    return glyphs, scale


def _ink_bounds(glyphs, scale):
    left = glyphs[0][0] * scale
    right = (glyphs[-1][0] + glyphs[-1][2]) * scale
    top = min(y for _, y, _, _ in glyphs) * scale
    bottom = max(y + len(rows) for _, y, _, rows in glyphs) * scale
    return left, right, top, bottom


def text_size(value, font):
    """Return the ink width and height before clipping."""
    glyphs, scale = _glyphs(value, font)
    if not glyphs:
        return 0, 0
    left, right, top, bottom = _ink_bounds(glyphs, scale)
    return right - left, bottom - top


def fit_text(value, font, width, height, *, scroll=False):
    """Keep the selected font if it fits and use a smaller font only as needed."""
    scroll = scroll and font not in RASTER_FONTS
    for candidate in FIT_FONTS[FIT_FONTS.index(font):]:
        ink_width, ink_height = text_size(value, candidate)
        if ink_height <= height and (scroll or ink_width <= width):
            return value, candidate
    font = "small"
    for count in range(min(len(value), width), 0, -1):
        shortened = value[:count].rstrip() + "..."
        ink_width, ink_height = text_size(shortened, font)
        if ink_width <= width and ink_height <= height:
            return shortened, font
    for mark in ("...", ".", ""):
        ink_width, ink_height = text_size(mark, font)
        if ink_width <= width and ink_height <= height:
            return mark, font
    return "", font


def raster_text(value, font, align, width, height):
    """Align and clip bitmap glyphs at the selected size."""
    glyphs, scale = _glyphs(value, font)
    if not glyphs:
        return []
    left, right, top, bottom = _ink_bounds(glyphs, scale)
    spare = width - (right - left)
    x_origin = (int(spare / 2) if align == "center" else spare if align == "end" else 0) - left
    y_origin = int((height - (bottom - top)) / 2) - top
    emitted = set()
    coordinates = []
    for x, y, glyph_width, rows in glyphs:
        for row, bits in enumerate(rows):
            for col in range(glyph_width):
                if not bits & (1 << col):
                    continue
                x_pixel = x_origin + (x + col) * scale
                y_pixel = y_origin + (y + row) * scale
                for dy in range(scale):
                    for dx in range(scale):
                        pixel = (x_pixel + dx, y_pixel + dy)
                        if 0 <= pixel[0] < width and 0 <= pixel[1] < height and pixel not in emitted:
                            emitted.add(pixel)
                            coordinates.extend(pixel)
    return coordinates
