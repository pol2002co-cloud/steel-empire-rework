"""Validate native row headers and every byte outside the story picture inset."""
import struct
from PIL import Image, ImageDraw
from archive import ROOT
from event_remaster import originals, sprites
from interface_skin import COLORS, PAL, font


def unpack(data):
    assert struct.unpack_from('<7I', data) == (0x454C525F, 1, 4, 250, 206, 250, 206)
    pixels = bytearray()
    trim = bytearray(data)
    for y in range(206):
        table = 28 + 4*y
        pos = table + struct.unpack_from('<I', data, table)[0]
        assert pos == 852 + y*255
        for length in (63, 63, 63, 61):
            assert data[pos] == 128 + length
            pixels.extend(data[pos+1:pos+1+length])
            pos += length+1
        assert data[pos] == (y == 205)
        if 17 <= y < 189:
            # Same four literal spans as the in-game ShowPicture copy loop.
            for offset, n in ((17, 47), (65, 63), (129, 63), (193, 45)):
                start = pos - 254 + offset
                trim[start:start+n] = bytes(n)
    assert data[pos+1:] == b'\x00'
    image = Image.frombytes('P', (250, 206), bytes(pixels))
    image.putpalette(PAL)
    return trim, image


def test_event_sprites():
    original = dict(originals())
    revised = sprites()
    assert len(revised) == 69 and original.keys() == revised.keys()
    samples = ['쥬디스2.spr', '밀레나1.spr', '유적6.spr']
    sheet = Image.new('RGB', (1110, 1440), '#132030')
    draw = ImageDraw.Draw(sheet)
    for col, title in enumerate(('원본', '리마스터')):
        draw.text((284 + col*542, 38), title, font=font(26), anchor='mm', fill='#f3d399')
    total = 0
    for name, data in revised.items():
        old_trim, old = unpack(original[name])
        new_trim, new = unpack(data)
        assert old_trim == new_trim and old.tobytes() != new.tobytes(), name
        reserved = set(range(16)) | set(range(224,240)) | {123, 124, 255}
        for a, b in zip(old.tobytes(), new.tobytes()):
            if a != b:
                assert a not in reserved and b not in reserved, name
                assert abs(a-b) == 1 and max(abs(r-s) for r,s in zip(COLORS[a], COLORS[b])) <= 28, (name, a, b)
                assert not (16 <= a <= 22 or 64 <= a <= 73), (name, a)
                total += 1
        if name in samples:
            row = samples.index(name)
            for col, image in enumerate((old, new)):
                rendered = image.convert('RGB').resize((500, 412), Image.Resampling.NEAREST)
                sheet.paste(rendered, (34 + 542*col, 84 + 456*row))
    assert set(samples) <= revised.keys()
    out = ROOT.parent / 'checks' / 'event-remaster.png'
    out.parent.mkdir(exist_ok=True)
    sheet.save(out)
    print(len(revised), 'illustrations,', total, 'inset pixels updated')


if __name__ == '__main__':
    test_event_sprites()
