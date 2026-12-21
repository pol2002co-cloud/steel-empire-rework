"""Restore the native event illustrations without re-encoding the picture frame."""
from unit_remaster import accent
from archive import SRC, decode, entries
from interface_skin import frames
from quest_art import FRAME_BYTES, WIDTH, HEIGHT

def originals():
    archive = (SRC / 'Event.pak').read_bytes()
    for name, packed, offset, length, size in entries(archive):
        chunk = archive[offset:offset + length]
        data = bytes(decode(chunk)) if packed else chunk
        assert len(data) == size == FRAME_BYTES
        yield name, data


def remaster(data):
    ((size, runs),) = frames(data)
    assert size == (250, 206) and sum(n for _, _, n in runs) == 250*206
    pixels = bytearray().join(data[pos:pos+n] for pos, _, n in runs)
    # Only the inset belongs to the illustration. Keep border and original
    # palette bytes intact, including dither used to mix skin tones.
    spans = [slice(y*250+16, y*250+16+WIDTH) for y in range(17, 17+HEIGHT)]
    src = bytearray().join(pixels[row] for row in spans)
    if set(src) == {24, 25, 26, 27}:
        dst = src.translate(bytes.maketrans(bytes([24,27]), bytes([23,28])))
    else:
        dst = accent(src, WIDTH, faces=True)
    for y, row in enumerate(spans):
        pixels[row] = dst[y*WIDTH:(y+1)*WIDTH]
    out = bytearray(data)
    for pos, x, n in runs:
        out[pos:pos+n] = pixels[x:x+n]
    return bytes(out)


def sprites():
    return {name: remaster(data) for name, data in originals()}
