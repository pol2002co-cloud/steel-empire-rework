"""Audit animation and bitmap structure, then compare native-palette samples."""
from pathlib import Path
import struct
from PIL import Image, ImageDraw
from effects_remaster import originals, sprites
from interface_skin import COLORS, SCENE_FILES, frames, PAL, font


def _offset(data):
    return 52+144*struct.unpack_from('<I',data,4)[0] if data[:4] == b'_LNK' else 0


def _cells(data):
    data = data[_offset(data):]
    for size,runs in frames(data):
        pixels = bytearray(size[0]*size[1])
        for pos,start,n in runs:
            pixels[start:start+n] = data[pos:pos+n]
        im = Image.frombytes('P',size,bytes(pixels))
        im.putpalette(PAL)
        im.info['transparency'] = 0
        yield im.convert('RGBA')


def _preview(old,new):
    rows = (
        ('폭발과 잔열','eblast01.nr2',2,(0,2,4,5)),
        ('회전 동작','돌기1.nr2',4,range(6)),
        ('무대 조명','rlight.nr2',2,(0,2,3,5)),
        ('전투 명령','ricon.nr2',3,(0,2,3,5,7,8,11,14)),
        ('카드','rcard.spr',2,(0,1,34,44,52)),
        ('퍼즐','rpiece2.spr',2,(0,2,5,7,11)),
    )
    sheet = Image.new('RGB',(1740,1430),'#14212e')
    draw = ImageDraw.Draw(sheet)
    for left,title,bank in ((25,'기존',old),(895,'개선',new)):
        draw.text((left,16),title,font=font(25),fill='#f2ce93')
        for j,(caption,name,zoom,ids) in enumerate(rows):
            top = 65+j*228
            draw.line((left,top,left+820,top),fill='#425265')
            draw.text((left,top+5),caption,font=font(16),fill='#c3d8e4')
            cells = list(_cells(bank[name]))
            pad = (820-sum(cells[i].width*zoom for i in ids))//(len(ids)+1)
            assert pad >= 0, (j,pad)
            x = left+pad
            for i in ids:
                im = cells[i]
                im = im.resize((im.width*zoom,im.height*zoom),Image.Resampling.NEAREST)
                y = top+218-im.height if j == 0 else top+30+(193-im.height)//2
                sheet.paste(im,(x,y),im)
                x += im.width+pad
    target = Path(__file__).resolve().parents[1]/'checks/effects-remaster.png'
    target.parent.mkdir(exist_ok=True)
    sheet.save(target)


def _motion(old,new):
    # Sample the link tracks at a common preview rate, including reused poses.
    tracks = []
    base = Image.new('RGB',(950,352),'#14212e')
    draw = ImageDraw.Draw(base)
    for left,title,bank in ((10,'기존',old),(485,'개선',new)):
        draw.text((left+224,21),title,font=font(22),fill='#f2ce93',anchor='mm')
        for name,x,y,scale in [('eblast01.nr2',left+143,237,2),
                               ('rlight.nr2',left+264,88,2),
                               ('돌기1.nr2',left+356,238,3)]:
            data = bank[name]
            n,delay = struct.unpack_from('<II',data,4)
            links = [struct.unpack_from('<I8xii',data,52+144*i) for i in range(n)]
            cells = [im.resize((im.width*scale,im.height*scale), Image.Resampling.NEAREST)
                     for im in _cells(data)]
            tracks.append((x,y,scale,links,cells,delay))
    film = []
    for tick in range(0,300,2):
        sheet = base.copy()
        for x,y,scale,links,cells,delay in tracks:
            step = tick//delay
            if delay == 4:
                step %= 15
                if step >= len(links):
                    continue
            ident,dx,dy = links[step % len(links)]
            im = cells[ident]
            sheet.paste(im,(x+dx*scale,y+dy*scale),im)
        film.append(sheet)
    target = Path(__file__).resolve().parents[1]/'checks/effects-remaster.gif'
    film[0].save(target,save_all=True,append_images=film[1:],loop=0,duration=40)


def test_effects():
    old = dict(originals())
    new = sprites()
    assert old.keys() == new.keys() and len(new) == 62
    assert not (new.keys() & (SCENE_FILES | {'rrhombus.nr2','rpoint.nr2'}))
    reserved = set(range(16)) | set(range(224,240)) | {123,124,255}
    # These tiny effects and the two-tone number glyphs have no safe shade step.
    untouched = {'edebri01.nr2','edebri05.nr2','ebulet01.nr2','ebulet02.nr2',
                 'ecritic01.nr2','rnumber.spr'}
    unique = logical = changed = total = 0
    for name,data in old.items():
        assert len(data) == len(new[name]), name
        assert (data == new[name]) == (name in untouched), name
        restored = bytearray(new[name])
        logical += struct.unpack_from('<I',data,4)[0]
        off = _offset(data)
        for i, (_,runs) in enumerate(frames(data[off:])):
            unique += 1
            for pos,_,length in runs:
                region = slice(off+pos,off+pos+length)
                total += length
                for a,b in zip(data[region],new[name][region]):
                    if a != b:
                        assert not {a,b} & reserved, (name,a,b)
                        if not (name == 'rcard.spr' and i == 52):
                            assert abs(a-b) == 1 and max(abs(r-s) for r,s in zip(COLORS[a], COLORS[b])) <= 28, (name,a,b)
                        changed += 1
                restored[region] = data[region]
        # Includes all original link records, timing, anchors and skips.
        assert restored == data, name
    assert unique == 538 and logical == 654 and 0 < changed < total//2
    print(f'PASS {len(new)} files, {unique} images, {logical} entries, {changed}/{total} pixels')
    if __name__ == '__main__':
        _preview(old,new)
        _motion(old,new)


if __name__ == '__main__':
    test_effects()
