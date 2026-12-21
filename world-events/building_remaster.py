"""Paint completed facilities, construction stages and battle scenery in place."""
import struct
from PIL import ImageDraw
from archive import SRC, decode, entries
from interface_skin import SCENE_FILES, RESERVED, KEEP_SLOT, building, enamel, recolor

BACKDROPS={f'bg{scene}{variant}.spr' for scene in ('field','city','sky') for variant in range(6)}
ICONS={'비행기포탑.spr','비행기동체.spr','research.spr','struct.spr'}

def originals():
    for arc in ('Building','Bg','Data'):
        blob=(SRC/(arc+'.pak')).read_bytes()
        for name,packed,start,length,size in entries(blob):
            if arc!='Building' and name not in BACKDROPS|ICONS:continue
            if arc=='Building':assert name.endswith('.nr2')
            assert name not in SCENE_FILES
            part=blob[start:start+length]
            data=bytes(decode(part)) if packed else part
            assert len(data)==size
            yield name,data

def artwork_offset(data):
    if data[:4]==b'_RLE':return 0
    assert data[:4]==b'_LNK'
    off=52+144*struct.unpack_from('<I',data,4)[0]
    assert data[off:off+4]==b'_RLE'
    return off

def landscape(name,p):
    assert p.size==(640,370)
    return enamel(p,'sky' if name.startswith('bgsky') else 'city')
# Local coordinates on the animation cels, shared across aliases.
WINDOWS={
    '관청':((28,32),(66,61),(92,81)), '시청':((60,52),(99,58)),
    '정부청사':((64,29),(72,80)), '창고':((24,34),(62,30)),
    '항공기상점':((28,39),(32,41)), '교역소':((49,34),(60,38)),
    '차량공장1':((21,51),(45,57)), '차량공장2':((22,39),(83,49)),
    '차량공장3':((42,25),(88,52)), '병기창2':((35,42),(76,42)),
    '병기창3':((29,59),(35,61)), '연구소1':((35,30),),'연구소2':((24,18),(67,52)),
}

def facility(name,i,p):
    out=building(i,p)
    key=name[:-4].replace(' level','')
    d=ImageDraw.Draw(out)
    if key in ('공항','공항m'):
        for x,y in ((41,91),(78,73)):
            for j in range(7):
                a=x+10*j;b=y+5*j
                d.line((a,b,a+2,b+1),210)
                d.point((a,b),208)
        for x,y in ((20,32),(56,6)):
            d.line((x-1,y,x+1,y),70)
            d.point((x,y),209)
    elif key.startswith('항공기공장') and key[-1] in '123':
        left,right={'1':((10,69),(49,89)),'2':((10,96),(40,112)),'3':((10,82),(49,101))}[key[-1]]
        for x,y in (left,right):
            for step in range(4):
                a=x+7*step;b=y-round(3.5*step)
                d.line((a,b,a+2,b-1),240)
                d.point((a,b),208)
    for x,y in WINDOWS.get(key,()):
        d.rectangle((x-2,y-2,x+2,y+3),fill=95)
        d.rectangle((x-1,y-1,x+1,y+2),fill=211)
        d.line((x-1,y-1,x+1,y-1),209)
        d.line((x,y-2,x,y+2),102)
    return out

def remaster(name,data):
    def paint(i,p):
        if name in BACKDROPS:out=landscape(name,p)
        elif name in ICONS:out=building(i,p) if name=='struct.spr' else enamel(p,'works')
        else:out=facility(name,i,p)
        out.paste(p,mask=p.point(KEEP_SLOT,'L'))
        return out
    off=artwork_offset(data)
    return data[:off]+bytes(recolor(data[off:],paint))

def sprites():
    result={name:remaster(name,data) for name,data in originals()}
    assert len(result)==77+len(BACKDROPS)+len(ICONS)
    return result
