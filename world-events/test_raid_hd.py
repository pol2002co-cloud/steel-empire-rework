"""Check the HD renderer's native references against the packed game frames."""
from PIL import Image, ImageDraw

from archive import ROOT
from field_sprites import BOSSES, field, raid_header, sprite
from interface_skin import PAL, font
from legend_combat_art import ART, RAID_FRAMES, VARIANTS
from raid_hd_sources import sprites
from unit_remaster import remaster


def check(pairs):
    assert len(RAID_FRAMES) == 16 and len(pairs) == 24
    assert len({native.tobytes() for native, _ in pairs}) == 24
    for native, hd in pairs:
        assert native.mode == 'P' and hd.mode == 'RGBA'
        assert hd.size == (3*native.width, 3*native.height)
        mask = hd.getchannel('A').resize(native.size, Image.Resampling.BOX)
        mismatch = sum(bool(p) != (a >= 128) for p,a in zip(native.tobytes(), mask.tobytes()))
        assert mismatch < native.width*native.height//30
    for filename, (native, _) in zip(RAID_FRAMES, pairs):
        old = sprite((ART / filename).read_bytes())
        assert native.height > old.height, filename
    data = raid_header()
    def numbers(name):
        return list(map(int, data.split(name+'[] = {')[1].split('}')[0].split(',')))
    offsets, ink = numbers('raid_offsets'), numbers('raid_pixels')
    for idx, (native, _) in enumerate(pairs[16::2]):
        assert native.size == (96, 72)
        expected = bytearray(96*72)
        for y in range(72):
            start, end = offsets[72*idx+y:72*idx+y+2]
            at = y*96+ink[start]
            expected[at:at+end-start-1] = bytes(ink[start+1:end])
        assert expected == native.tobytes()
        assert native.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes() == pairs[17+2*idx][0].tobytes()


def preview(pairs):
    canvas = Image.new('RGB', (1570, 1510), '#162128')
    draw = ImageDraw.Draw(canvas)
    def old_view(img):
        img.putpalette(PAL)
        rgba = img.convert('RGB')
        rgba.putalpha(img.point([0]+[255]*255, 'L'))
        return rgba.resize((img.width*3, img.height*3), Image.Resampling.NEAREST)
    def paste(img, x, y):
        canvas.paste(img, (x-img.width//2, y-img.height), img)
    rows = [('기존 지도',90,228), ('새 지도',230,474), ('기존 전투',476,742),
            ('새 전투',744,1102), ('포격',1104,1462)]
    for label, top, bottom in rows:
        draw.rectangle((0,top,1569,bottom), fill='#475558' if label.startswith('기존') else '#526365')
        draw.text((28,(top+bottom)//2), label, font=font(24), anchor='lm', fill='#fcf0ca')
    for i, name in enumerate(BOSSES):
        x = 310+357*i
        draw.text((x,45), VARIANTS[i+4][0]['name'], font=font(25), anchor='mm', fill='#efcc81')
        filename = name + 'std.nr2'
        old = sprite(remaster(filename.split('-')[-1], (ART/filename).read_bytes()))
        paste(old_view(field(old, flying=i==2, shadow=True)), x, 219)
        paste(pairs[16+2*i][1], x, 461)
        paste(old_view(old), x, 725)
        paste(pairs[4*i][1], x, 1083)
        paste(pairs[4*i+1][1], x, 1442)
    draw.text((785,1485), '같은 배율에서 비교한 레이드 보스 4종', font=font(18), anchor='mm', fill='#f4dca7')
    path = ROOT.parent / 'checks' / 'raid-hd.png'
    path.parent.mkdir(exist_ok=True)
    canvas.save(path)


if __name__ == '__main__':
    pairs = list(sprites())
    check(pairs)
    preview(pairs)
    print('PASS 16 enlarged battle poses, 8 field poses, row packing, coverage and 3x artwork')
