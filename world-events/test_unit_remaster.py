"""Check that every pixel edit stays inside an existing native literal run."""
import struct
from pathlib import Path
from PIL import Image, ImageDraw
from field_sprites import sprite
from interface_skin import COLORS, PAL, font, frames
from unit_remaster import accent, originals, sprites


def test_native_edges():
    # Even surrounded by ink, a face or an isolated dot must keep its tone.
    dot = bytearray([175]*25)
    dot[12] = 68
    assert accent(dot, 5) == dot
    dot[13] = 68
    assert accent(dot, 5, faces=True) == dot
    assert accent(dot, 5)[12] == 67
    dot[7] = 0
    assert accent(dot, 5)[12] == 68

ROWS = [
    ('보병', 4, 'haafstd hdbfstd hecfstd hdffstd hfefstd'),
    ('궤도 차량', 2, 'tkbfstd tkcfstd tkgfstd'),
    ('항공기', 2, 'pkbfstd pkdfstd pkffstd pkhfstd'),
    ('차체와 포탑', 2, 'tbdf tbkf tpsfstd tpvfstd'),
    ('월드맵', 3, 'mcha3std mchh3std aird3std boba3std'),
    ('성벽과 대형 병기', 1, 'wbffstd xbcstd'),
]


def preview(old, new):
    canvas = Image.new('RGB', (1360, 1100), '#172331')
    draw = ImageDraw.Draw(canvas)
    for x, title, source in [(84, '원본', old), (758, '리마스터', new)]:
        draw.text((x + 260, 35), title, font=font(24), fill='#f2d196', anchor='mm')
        for row, (label, scale, names) in enumerate(ROWS):
            top = 66 + row * 164
            height = 194 if row == 5 else 157
            draw.rectangle((x-72, top, x+580, top+height), fill='#596260')
            draw.text((x-57, top+9), label, font=font(15), fill='#f0ece1')
            items = [sprite(source[name+'.nr2']) for name in names.split()]
            gap = (615 - sum(im.width for im in items)*scale) // (len(items)+1)
            assert gap > 0
            left = x - 51 + gap
            for im in items:
                im.putpalette(PAL)
                im = im.resize((im.width*scale, im.height*scale), Image.Resampling.NEAREST)
                canvas.paste(im.convert('RGB'), (left, top + height - 12 - im.height),
                             im.point([0]+[255]*255, 'L'))
                left += im.width + gap
    path = Path(__file__).resolve().parents[1] / 'checks' / 'unit-remaster.png'
    path.parent.mkdir(exist_ok=True)
    canvas.save(path)


def test_native_sprites():
    old = dict(originals())
    new = sprites()
    assert old.keys() == new.keys() and len(new) == 1303
    assert not any(name.startswith('r') for name in new)
    reserved = set(range(16)) | set(range(224, 240)) | {123, 124, 255}
    count = changed = total = visible = 0
    for name, before in old.items():
        after = new[name]
        assert len(before) == len(after), name
        start = total
        restored = bytearray(after)
        off = 52 + struct.unpack_from('<I', before, 4)[0] * 144
        for _, runs in frames(before[off:]):
            count += 1
            for pos, _, length in runs:
                area = slice(off+pos, off+pos+length)
                restored[area] = before[area]
                total += length
                for a, b in zip(before[area], after[area]):
                    if a != b:
                        assert a not in reserved and b not in reserved, (name, a, b)
                        assert abs(a-b) == 1 and max(abs(r-s) for r,s in zip(COLORS[a], COLORS[b])) <= 28, (name, a, b)
                        changed += 1
        assert restored == before, name
        # The five empty placeholders and one sparse sprite have no eligible edge.
        assert (before != after) == (total > start and name != 'xpalstd.nr2'), name
        visible += total > start
    assert count == 4980 and visible == 1298 and 0 < changed < total // 2
    print(len(new), 'sprites,', count, 'frames,', changed, 'of', total, 'pixels changed')
    preview(old, new)


if __name__ == '__main__':
    test_native_edges()
    test_native_sprites()
