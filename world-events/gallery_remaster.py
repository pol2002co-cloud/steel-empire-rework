"""Relight the native, indexed gallery without moving a single RLE record."""
import struct
from unit_remaster import accent


def _frames(bank):
    if bank[:4] != b'_RLE':
        raise ValueError('Expected a Steel Empire sprite bank')
    count, = struct.unpack_from('<I', bank, 4)
    for offset in struct.unpack_from(f'<{count}I', bank, 8):
        start = offset + 8
        w, h = struct.unpack_from('<II', bank, start)
        pixels = bytearray(w*h)
        spans = []
        for y in range(h):
            entry = start + 16 + y*4
            pos = entry + struct.unpack_from('<I', bank, entry)[0]
            x = 0
            while bank[pos] > 1:
                op = bank[pos]
                pos += 1
                run = op & 63
                if not run or op >> 6 not in (1, 2) or x+run > w:
                    raise ValueError('Invalid gallery run')
                if op & 128:
                    pixels[y*w+x:y*w+x+run] = bank[pos:pos+run]
                    spans.append((pos, y*w+x, run))
                    pos += run
                x += run
            if x != w:
                raise ValueError('Invalid gallery row width')
        yield w, h, pixels, spans


def _paint(bank, faces):
    result = bytearray(bank)
    for w, h, src, spans in _frames(bank):
        dst = accent(src, w, faces)
        # Keep original scanline offsets, skip runs and terminators.
        for pos, start, length in spans:
            result[pos:pos+length] = dst[start:start+length]
    return bytes(result)


def enhance(portraits, figures, icons):
    return _paint(portraits, True), _paint(figures, True), _paint(icons, False)
