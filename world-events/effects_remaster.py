"""Battle FX and mini-game artwork using the original animation tracks."""
import struct
from PIL import Image, ImageDraw
from archive import SRC, entries, decode
from interface_skin import SCENE_FILES, frames
from unit_remaster import LIGHT, DARK, shade_bank


def originals():
    for pack in ('Battle.pak', 'MiniGame.pak'):
        data = (SRC/pack).read_bytes()
        for name, compressed, offset, size, raw in entries(data):
            # The targeting rhombus contains only reserved green mask pixels.
            if name in SCENE_FILES or name == 'rrhombus.nr2':
                continue
            payload = data[offset:offset+size]
            payload = decode(payload) if compressed else payload
            assert len(payload) == raw and name.endswith(('.spr','.nr2'))
            yield name, bytes(payload)


def _back(base):
    # Guilloche diamonds, engine wings and a brass compass on midnight enamel.
    p = Image.new('P',base.size,188)
    d = ImageDraw.Draw(p)
    for x in range(-96,168,9):
        d.line((x,0,x+95,95),186)
        d.line((x,0,x-95,95),186)
    for inset, color in ((0,191),(1,211),(3,245),(5,182)):
        d.rounded_rectangle((inset,inset,70-inset,95-inset),4,outline=color)
    for x in (10,60):
        for y in (10,85):
            d.polygon([(x,y-3),(x+3,y),(x,y+3),(x-3,y)],211)
    for y in (19,76):
        d.line((17,y,53,y),245)
        d.polygon([(35,y-6),(41,y),(35,y+6),(29,y)],188,211)
        d.ellipse((34,y-1,36,y+1),209)
    for i in range(4):
        y = 37+5*i
        d.line((8+3*i,y,62-3*i,y),212,3)
        d.line((8+3*i,y-1,62-3*i,y-1),209)
    for r, c in ((18,191),(17,211),(15,188),(13,183),(12,93)):
        d.ellipse((35-r,48-r,35+r,48+r),c)
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        tip = (35+dx*15,48+dy*20)
        d.polygon([(35,48),tip,(35+dy*4,48-dx*4)],209)
        d.polygon([(35,48),tip,(35-dy*4,48+dx*4)],244)
    d.ellipse((32,45,38,51),131,210)
    d.point((34,47),160)
    return p


def _retouch(name, data):
    off = 0
    if name.endswith('.nr2'):
        assert data[:4] == b'_LNK'
        off = 52 + 144*struct.unpack_from('<I', data, 4)[0]
    if name not in ('rcard.spr', 'ricon.nr2', 'rpkicon.spr'):
        return data[:off] + shade_bank(data[off:], faces=not name.isascii())

    # Use the same mapping across all frames so lettering never flickers.
    cards = name == 'rcard.spr'
    bright = (52,53,54,144,145,163,193,194,195,196,197,198) if cards else range(241,247)
    dark = (74,75,156,60,61,218,219) if cards else (26,27,28,29,202,203,204)
    lut = bytearray(range(256))
    for c in bright:
        lut[c] = LIGHT[c]
    for c in dark:
        lut[c] = DARK[c]
    out = bytearray(data)
    for i, (size, runs) in enumerate(frames(data[off:])):
        back = _back(Image.new('P', size)).tobytes() if cards and i == 52 else None
        for pos, start, n in runs:
            region = slice(off+pos, off+pos+n)
            src = data[region]
            if back is not None:
                out[region] = bytes(c if c < 16 or c in (123,124,255) or 224 <= c < 240 else b
                                    for c,b in zip(src, back[start:start+n]))
            else:
                out[region] = src.translate(lut)
    return bytes(out)


def sprites():
    return {name:_retouch(name,data) for name,data in originals()}
