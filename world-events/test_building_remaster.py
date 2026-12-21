"""Native pixel-run boundaries, registration, palettes and construction art."""
from collections import Counter
from PIL import Image, ImageDraw
from archive import ROOT
from building_remaster import originals, sprites, RESERVED, artwork_offset
from interface_skin import frames, font, SCENE_FILES, PAL, enamel
from test_forum_art import first

def preview(old,new):
    sheet=Image.new('RGB',(1304,1600),'#07141e')
    d=ImageDraw.Draw(sheet)
    for x,heading,assets in ((8,'원본',old),(656,'리마스터',new)):
        d.text((x,6),heading,font=font(19),fill='#edc889')
        def still(name):
            data=assets[name]
            return first(data[artwork_offset(data):])
        for row,names in enumerate((('관청','병기창3','공항','차량공장3'),('정부청사','연구소2','시청','항공기공장3'))):
            top=41+row*145
            d.rectangle((x,top,x+639,top+138),fill='#415456')
            for col,name in enumerate(names):
                p=still(name+'.nr2')
                sheet.paste(p,(x+col*160+(160-p.width)//2,top+133-p.height),p.point([0]+[255]*255,'L'))
        for row,name in enumerate(('bgsky1.spr','bgcity1.spr','bgfield4.spr')):
            sheet.paste(still(name),(x,334+row*378))
    path=ROOT.parent/'checks/building-remaster.png'
    path.parent.mkdir(exist_ok=True)
    sheet.crop((0,0,1304,1468)).save(path)

def test_original_colours():
    # Keep blue sky, warm stone and dark metal distinct on the game palette.
    p=Image.frombytes('P',(256,1),bytes(range(256)))
    p.putpalette(PAL)
    for style in ('city','sky','desk','works','interior'):
        art=enamel(p,style)
        assert art.getpalette()==list(PAL)
        for i,j in enumerate(art.tobytes()):
            assert (i==j if i in RESERVED else j not in RESERVED)
        rgb=art.convert('RGB')
        r,g,b=rgb.getpixel((114,0))
        assert b>r and b>g
        r,g,b=rgb.getpixel((24,0))
        assert r>g>b
        assert len(set(art.tobytes()[150:160]))>=7

def test_building_sprites():
    old=dict(originals())
    new=sprites()
    assert len(new)==99 and old.keys()==new.keys() and not SCENE_FILES.intersection(new)
    counts=Counter()
    total=0
    for name,data in old.items():
        updated=new[name]
        assert len(data)==len(updated) and data!=updated,name
        off=artwork_offset(data)
        restored=bytearray(updated)
        for size,runs in frames(data[off:]):
            counts[name.split('.')[-1]]+=1
            for j,_,length in runs:
                section=slice(off+j,off+j+length)
                for a,b in zip(data[section],updated[section]):
                    if a==b:continue
                    assert a not in RESERVED and b not in RESERVED,(name,a,b)
                    total+=1
                restored[section]=data[section]
        assert restored==data,name
    print('PASS',len(new),'files',counts,total,'changed pixels. Native registration and reserved palette preserved.')
    preview(old,new)

if __name__=='__main__':
    test_original_colours()
    test_building_sprites()
