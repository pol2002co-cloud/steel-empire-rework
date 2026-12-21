"""Relight native battle and overworld animations, preserving their RLE layout."""
import struct

from archive import SRC, entries, decode
from interface_skin import COLORS, frames

PACKS = ('Human', 'Machine', 'Body', 'Turret', 'World')


def originals():
    for pack in PACKS:
        source = (SRC / (pack + '.pak')).read_bytes()
        for name, compressed, offset, length, size in entries(source):
            if pack == 'World' and not name.startswith(('air', 'mch', 'bob', 'min')):
                continue  # Never mask the cursor supplied by patch102.
            item = source[offset:offset + length]
            data = decode(item) if compressed else item
            assert len(data) == size and name.endswith('.nr2')
            yield name, bytes(data)


# Each run in steel.pal goes from light to dark. Never cross a hue boundary,
# animate a reserved entry, or replace solid ink with a coloured shadow.
LUMA = bytes((3*r + 6*g + b) // 10 for r, g, b in COLORS)
LIGHT = bytearray(range(256))
DARK = bytearray(range(256))
for first, last in ((16,31), (32,47), (48,62), (64,79), (80,95), (96,105),
                    (106,119), (128,134), (136,143), (144,159), (160,174),
                    (176,191), (192,206), (210,222), (240,254)):
    for c in range(first, last):
        if max(abs(a-b) for a,b in zip(COLORS[c], COLORS[c+1])) <= 28:
            LIGHT[c+1] = c
            DARK[c] = c+1
SKIN = frozenset((*range(16,23), *range(48,55), *range(64,74), *range(192,198)))


def accent(src, w, faces=False):
    """Reinforce broad edges by one shade. Preserve isolated dots and dither."""
    dst = bytearray(src)
    lum = src.translate(LUMA)
    for i in range(w+1, len(src)-w-1):
        c = src[i]
        v = lum[i]
        if v < 36 or v > 214 or (faces and c in SKIN) or i % w in (0, w-1):
            continue
        # Ignore the transparent surround. An edge must have support from a
        # matching neighbour, so individual stipples do not turn into glare.
        neighbours = src[i-w], src[i+w], src[i-1], src[i+1]
        if c not in neighbours or 0 in neighbours or 124 in neighbours:
            continue
        diff = 4*v - lum[i-w] - lum[i+w] - lum[i-1] - lum[i+1]
        if diff >= 72:
            dst[i] = LIGHT[c]
        elif diff <= -88 and v >= 72:
            dst[i] = DARK[c]
    return dst


def shade_bank(bank, faces=False):
    out = bytearray(bank)
    for (w,h), runs in frames(bank):
        src = bytearray(w*h)
        for pos, start, n in runs:
            src[start:start+n] = bank[pos:pos+n]
        dst = accent(src, w, faces)
        for pos, start, n in runs:
            out[pos:pos+n] = dst[start:start+n]
    return bytes(out)


def remaster(name, data):
    assert data[:4] == b'_LNK'
    offset = 52 + 144 * struct.unpack_from('<I', data, 4)[0]
    human = name.startswith(('h', 'bob', 'min'))
    return bytes(data[:offset]) + shade_bank(data[offset:], human)


def sprites():
    return {name: remaster(name, data) for name, data in originals()}
