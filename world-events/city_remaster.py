"""Light the remaining city maps without touching their scene graphs or hit grids."""
import re
import struct
from PIL import Image
from interface_skin import PAL, MAP_UI, enamel, building, recolor
from archive import SRC, entries, decode


def city(source):
    kind, layers, width, height, has_image = struct.unpack_from('<5I',source,4)
    assert (kind, layers, height, has_image)==(1,1,480,1) and width in (640,960,1280)
    end=67+width*height
    canvas=Image.frombytes('P',(width,height),source[67:end])
    canvas.putpalette(PAL)
    relief=enamel(canvas)
    out=bytearray(source)
    out[67:end]=relief.tobytes()
    blocks=[m.start()+end for m in re.finditer(b'_RLE',source[end:])]
    assert len(blocks)==struct.unpack_from('<I',source,40)[0]
    for a,b in zip(blocks,blocks[1:]+[len(source)]):
        out[a:b]=recolor(source[a:b],building)
    return bytes(out)


def maps():
    data=(SRC/'Map.pak').read_bytes()
    for name,packed,at,size,length in entries(data):
        if not name.endswith('.map') or name in MAP_UI:
            continue
        code=data[at:at+size]
        original=bytes(decode(code)) if packed else code
        assert len(original)==length
        yield name,original


def sprites():
    return {name:city(original) for name,original in maps()}
