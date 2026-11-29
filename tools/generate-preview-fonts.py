"""Convert the OFL bitmap glyphs from the AWTRIX NG 1.2.3 source archive."""

import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

SOURCE = 'awtrix-ng-1.2.3'
NUMBER = r'(?:0x[0-9a-fA-F]+|\d+)'


def array(header, name):
    match = re.search(rf'\b{re.escape(name)}\[\]\s*=\s*\{{(.*?)\n\}};', header, re.S)
    if not match:
        raise ValueError(f'Missing font table {name}')
    return match[1]


def numbers(value):
    return [int(token, 0) for token in re.findall(r'-?0x[0-9a-fA-F]+|-?\d+', value)]


def encode_glyph(glyph, bitmap):
    offset, width, height, advance, x, y = glyph
    pixels = [(bit % width, bit // width) for bit in range(width * height)
              if bitmap[offset + bit // 8] & (0x80 >> (bit % 8))]
    if not pixels:
        return [advance, 0, 0, 0]
    left = min(col for col, _ in pixels)
    top = min(row for _, row in pixels)
    span = 1 + max(col for col, _ in pixels) - left
    rows = [0] * (1 + max(row for _, row in pixels) - top)
    for col, row in pixels:
        rows[row - top] |= 1 << (col - left)
    return [advance, x + left, y + top, span, *rows]


def read_font(header, first, last, table, ranges, bitmap):
    glyphs = [encode_glyph(numbers(record), bitmap)
              for record in re.findall(r'\{([^{}]+)\}', array(header, table))]
    by_codepoint = {codepoint: glyphs[codepoint - first] for codepoint in range(first, last + 1)}
    used_slots = set(range(1, last - first + 2))
    for raw_start, raw_end, indices in re.findall(rf'\{{\s*({NUMBER}),\s*({NUMBER}),\s*(\w+)\s*\}}', array(header, ranges)):
        start, end = int(raw_start, 0), int(raw_end, 0)
        slots = numbers(array(header, indices))
        if len(slots) != end - start + 1:
            raise ValueError(f'Invalid range {indices}')
        used_slots.update(slot for slot in slots if slot)
        by_codepoint.update({start + i: glyphs[slot - 1] for i, slot in enumerate(slots) if slot})
    if used_slots != set(range(1, len(glyphs) + 1)) or 63 not in by_codepoint:
        raise ValueError(f'Incomplete font {table}')
    return dict(sorted(by_codepoint.items()))


def main():
    destination = Path(__file__).resolve().parent.parent / 'custom_components/tc002_control_center/frontend'
    with ZipFile(sys.argv[1]) as archive:
        header = archive.read(f'{SOURCE}/src/media/MatrixFonts.h').decode('utf-8')
        legacy = archive.read(f'{SOURCE}/src/media/AwtrixFont.h').decode('utf-8')
        notice = archive.read(f'{SOURCE}/LICENSES/MIT-Matrix-Fonts.txt')
    header = re.sub(r'//[^\n]*', '', header)
    legacy = re.sub(r'//[^\n]*', '', legacy)
    bitmap = numbers(array(header, 'kMatrixFontBitmap'))
    legacy_bitmap = numbers(array(legacy, 'AwtrixBitmaps'))
    first, last = (int(re.search(rf'kAwtrixFont{name}\s*=\s*({NUMBER})', legacy)[1], 0) for name in ('First', 'Last'))
    fonts = {name: read_font(legacy, first, last, f'AwtrixGlyphs{name.title()}', f'AwtrixRanges{name.title()}',
                             legacy_bitmap) for name in ('small', 'large')}
    for font_id, table in re.findall(r'\{"(matrix-[^\"]+)",\s*&([^,]+),', array(header, 'kMatrixFontEntries')):
        font = re.search(rf'\b{table}\s*=\s*\{{[^,]+,\s*(\w+),\s*(\d+),\s*(\d+),\s*\d+,\s*(\w+),', header)
        fonts[font_id] = read_font(header, int(font[2]), int(font[3]), font[1], font[4], bitmap)
    if len(fonts) != 12:
        raise ValueError('The native TC002 catalog must contain twelve fonts')
    with (destination / 'preview-fonts.js').open('w', encoding='utf-8', newline='\n') as file:
        file.write('// Font data from AWTRIX NG v1.2.3 (bf0e70c), src/media/MatrixFonts.h and AwtrixFont.h.\n'
                   '// Copyright (c) 2026 Trip5 and Stephan Muehl (Blueforcer). SPDX-License-Identifier: OFL-1.1.\n'
                   '// Conversion trims glyphs to their ink bounds and keeps the original layout metrics.\n'
                   '// Full license and notices: preview-fonts-license.txt. Regenerate with tools/generate-preview-fonts.py.\n'
                   'export const PREVIEW_FONTS = {\n')
        for font_id, glyphs in fonts.items():
            file.write(f'  "{font_id}": {{\n')
            for codepoint, glyph in glyphs.items():
                file.write(f'    {codepoint}: {json.dumps(glyph, separators=(",", ":"))},\n')
            file.write('  },\n')
        file.write('};\n')
    (destination / 'preview-fonts-license.txt').write_bytes(notice)
    with (destination.parent / 'raster_font_data.py').open('w', encoding='utf-8', newline='\n') as file:
        file.write('"""Generated from AWTRIX NG 1.2.3 by tools/generate-preview-fonts.py.\n'
                   'Copyright (c) 2026 Trip5 and Stephan Muehl (Blueforcer). SPDX-License-Identifier: OFL-1.1.\n'
                   'Full license and notices: frontend/preview-fonts-license.txt.\n"""\n\n'
                   'PIXEL_GLYPHS = {\n')
        for font_id in fonts:
            file.write(f'    "{font_id}": {{\n')
            for codepoint, glyph in fonts[font_id].items():
                file.write(f'        {codepoint}: {tuple(glyph)!r},\n')
            file.write('    },\n')
        file.write('}\n')


if __name__ == '__main__':
    main()
