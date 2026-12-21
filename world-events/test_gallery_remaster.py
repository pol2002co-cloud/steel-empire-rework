"""Exercise all three real, extended banks and render native-palette samples."""
from pathlib import Path
import struct

from PIL import Image, ImageDraw, ImageFont
from frontier_assets import east_items
from gallery_remaster import _frames, enhance
from interface_skin import COLORS
from officer_art import extend_tables
from prepare_boss_facing_art import PALETTE
from samurai_native import expand

ROOT = Path(__file__).resolve().parent


def _source():
    data = ROOT/'extracted/Data.pak'
    char = bytearray((data/'char.dat').read_bytes())
    items = bytearray((data/'item.dat').read_bytes())
    return (*expand(char, extend_tables(char)), east_items(items))


def _check(before, after, count):
    assert len(before) == len(after)
    assert struct.unpack_from('<I', after, 4) == (count,)
    restored = bytearray(after)
    changes = total = 0
    for ident, (w,h,src,spans) in enumerate(_frames(before), 1):
        changed = 0
        for pos, start, length in spans:
            old = before[pos:pos+length]
            new = after[pos:pos+length]
            restored[pos:pos+length] = old
            for a,b in zip(old, new):
                if a < 16 or a in (123,124,255) or 224 <= a <= 239:
                    assert a == b
                if a != b:
                    assert abs(a-b) == 1 and max(abs(r-s) for r,s in zip(COLORS[a], COLORS[b])) <= 28, (ident, a, b)
                    if count != 87:
                        assert not (16 <= a <= 22 or 64 <= a <= 73), (ident, a)
                    changed += 1
            total += length
        changes += changed
        if not changed:
            assert count == 87 and ident in (63,75), (count, ident)
    # Full byte comparison outside opaque pixel runs, including all skips.
    assert restored == before
    assert 0 < changes < total // 2
    print(f'PASS {count} frames, {changes}/{total} pixels changed, all RLE metadata intact')


def _draw(sheet, bank, ids, x, y, size, scale):
    for ident,(w,h,pixels,_) in enumerate(_frames(bank),1):
        if ident not in ids:
            continue
        tile = Image.frombytes('P', (w,h), bytes(pixels))
        tile.putpalette(PALETTE)
        tile.info['transparency'] = 0
        tile = tile.convert('RGBA').resize((w*scale,h*scale), Image.Resampling.NEAREST)
        left = x + ids.index(ident)*size + (size-w*scale)//2
        sheet.paste(tile,(left,y),tile)


def _preview(banks):
    path = ROOT.parent/'checks/gallery-remaster.png'
    path.parent.mkdir(exist_ok=True)
    sheet = Image.new('RGB',(1620,1310),'#14212e')
    draw = ImageDraw.Draw(sheet)
    def label(x,y,txt,px,color):
        draw.text((x,y), txt, font=ImageFont.truetype('malgunbd.ttf',px), fill=color)
    label(40,22,'강철제국   /   인물과 장비',32,'#efce91')
    label(1290,34,'원본 팔레트  ·  3배 확대',20,'#adc0d4')
    rows = (
        (0,[1,3,7,14,15,146,256],206,216,3,'초상화'),
        (1,[1,3,4,5,6,7,8,9,10,13,27],131,144,3,'병과'),
        (2,[1,3,7,13,18,27,31,36,42,45,47,49,52,83],103,96,3,'장비'),
        (2,[54,55,56,58,59,60,61,63,67,75,79,84,85,87],103,96,3,'훈장과 보물'),
    )
    y = 91
    for idx, ids, cell, height, scale, title in rows:
        draw.line((40,y-10,1580,y-10), fill='#52606b')
        label(34,y+8,title,18,'#efce91')
        for j,bank in enumerate(banks):
            label(34,y+height//2-7,('기존','개선')[j],19,('#9ba9b8','#dfedf7')[j])
            _draw(sheet, bank[idx], ids, 143,y,cell,scale)
            y += height+5
        y += 16
    sheet.save(path)


def test_gallery():
    before = _source()
    after = enhance(*before)
    for a,b,count in zip(before,after,(278,28,87)):
        _check(a,b,count)
    if __name__ == '__main__':
        _preview((before,after))


if __name__ == '__main__':
    test_gallery()
