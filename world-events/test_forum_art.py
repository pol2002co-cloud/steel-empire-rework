"""Compare original and remastered MAP graphics, including all object records."""
import re
import struct
from PIL import Image, ImageDraw
from archive import ROOT,SRC,entries,decode
from interface_skin import PAL,MAP_UI,WORLD_MAPS,SCENE_FILES,screens,frames,font

def verify_map(name,original,updated):
    assert len(original)==len(updated)
    if name in WORLD_MAPS:
        begin,end=194464,194464+2422*1024
    else:
        width,height=struct.unpack_from('<II',original,12)
        begin,end=67,67+width*height
    assert updated[:begin]==original[:begin] and updated[begin:end]!=original[begin:end],name
    # Remove only the known opaque pixel runs. Anything else is a logic change.
    restored=bytearray(updated)
    restored[begin:end]=original[begin:end]
    blocks=[m.start()+end for m in re.finditer(b'_RLE',original[end:])]
    assert len(blocks)==struct.unpack_from('<I',original,40)[0],name
    changed=0
    for a,b in zip(blocks,blocks[1:]+[len(original)]):
        for size,runs in frames(original[a:b]):
            dirty=False
            for j,_,n in runs:
                pos=a+j
                dirty |= original[pos:pos+n]!=updated[pos:pos+n]
                restored[pos:pos+n]=original[pos:pos+n]
            changed+=dirty
    assert restored==original,name
    if name=='시작메뉴.map':assert changed==44
    if name=='포룸.map':assert changed>=100
    return changed

def first(data):
    size,runs=next(frames(data))
    pixels=bytearray(size[0]*size[1])
    for j,x,n in runs:pixels[x:x+n]=data[j:j+n]
    im=Image.frombytes('P',size,bytes(pixels));im.putpalette(PAL)
    return im

def composite(name,data):
    if name.endswith('.spr'):return first(data)
    width,height=struct.unpack_from('<II',data,12)
    end=67+width*height
    im=Image.frombytes('P',(width,height),bytes(data[67:end]));im.putpalette(PAL)
    offsets=[m.start()+end for m in re.finditer(b'_RLE',data[end:])]
    count=struct.unpack_from('<I',data,24)[0]
    for rec in range(len(data)-80*count,len(data),80):
        k,x,y=struct.unpack_from('<Iii',data,rec+4)
        sprite=first(data[offsets[k]:])
        im.paste(sprite,(x,y),sprite.point([0]+[255]*255,'L'))
    if name=='포룸.map':im=im.crop((300,0,940,480))
    return im

if __name__=='__main__':
    old={}
    for arc in ('Map','Bg','Data','MiniGame'):
        b=(SRC/(arc+'.pak')).read_bytes()
        for name,flag,off,size,raw in entries(b):
            if name not in MAP_UI|SCENE_FILES:continue
            data=b[off:off+size]
            old[name]=decode(data) if flag else data
    new=screens()
    assert old.keys()==new.keys()
    for name,data in old.items():
        assert len(data)==len(new[name]) and data!=new[name],name
        if name in MAP_UI:
            print(name,verify_map(name,data,new[name]),'changed animation frames')
        else:
            assert list(frames(data))==list(frames(new[name]))
    print('PASS',len(new),'scenes. All animation runs, walk grids and object records preserved.')
    sheet=Image.new('RGB',(1304,1900),(8,19,25))
    d=ImageDraw.Draw(sheet)
    for x,assets,heading in ((8,old,'원본'),(656,new,'리마스터')):
        d.text((x,7),heading,font=font(18),fill=(235,191,107))
        y=42
        for name in ('포룸.map','시작메뉴.map','관청배경.spr','연구소배경.spr'):
            pic=composite(name,assets[name])
            sheet.paste(pic,(x,y))
            y+=pic.height+8
    path=ROOT.parent/'checks/forum-remaster.png'
    path.parent.mkdir(exist_ok=True)
    sheet.crop((0,0,sheet.width,y)).save(path)
