"""Native 8-bit interface: ink blue, oxidized steel and brass.
Preserve engine coordinates, frame indexes, transparent areas and palette.
Build from original game assets only, never from an installed reskin.
"""
from pathlib import Path
import struct
import re
from math import cos, sin, pi
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
from archive import ROOT, SRC, entries, decode

PAL=(ROOT/'extracted/Data.pak/steel.pal').read_bytes()[:768]
COLORS=[tuple(PAL[n:n+3]) for n in range(0,768,3)]
SCREENS=('용병조합','항공기상점','차량상점','교역소','총포상점','아이템상점','의뢰배경','관청배경',
         '인물보기','공항배경','병사훈련소배경','병기창배경','정비창배경','지상군단배경',
         '항공군단배경','창고배경','연구소배경','항공기공장배경','막사배경','차량공장배경',
         '건축사무소배경','startup','continue','concert','puzzle','poker')
SCENE_FILES={n+'.spr' for n in SCREENS}
def frames(data):
    assert data[:4]==b'_RLE'
    for i in range(struct.unpack_from('<I',data,4)[0]):
        start=8+struct.unpack_from('<I',data,8+4*i)[0]
        w,h=struct.unpack_from('<II',data,start)
        assert 0<w<=1024 and 0<h<=768
        runs=[]
        for y in range(h):
            a=start+16+4*y
            j=a+struct.unpack_from('<I',data,a)[0]
            x=0
            while data[j]>1:
                code=data[j];j+=1
                n=code&63
                assert n and code>>6 in (1,2)
                if code&128:runs.append((j,y*w+x,n));j+=n
                x+=n
            assert x<=w and data[j]==int(y==h-1)
        yield (w,h),runs

def recolor(data,render):
    out=bytearray(data)
    for i,(size,runs) in enumerate(frames(data)):
        pix=bytearray(size[0]*size[1])
        for j,x,n in runs:pix[x:x+n]=data[j:j+n]
        base=Image.frombytes('P',size,bytes(pix));base.putpalette(PAL)
        art=render(i,base)
        assert art.size==size and art.mode=='P'
        new=art.tobytes().replace(b'\0',b'\x5f')
        for j,x,n in runs:out[j:j+n]=new[x:x+n]
    return out

@lru_cache(maxsize=None)
def font(sz,latin=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('bahnschrift.ttf' if latin else 'malgunbd.ttf'),sz)
def label(im,x,y,text,sz=13,color=240,latin=False):
    face=font(sz,latin)
    a,b,c,d=face.getbbox(text)
    mask=Image.new('L',(c-a,d-b))
    ImageDraw.Draw(mask).text((-a,-b),text,font=face,fill=255)
    mask=mask.point(lambda v:255 if v>=96 else 0)
    pos=x-mask.width//2,y-mask.height//2
    im.paste(95,(pos[0]+1,pos[1]+1,pos[0]+1+c-a,pos[1]+1+d-b),mask)
    im.paste(color,(pos[0],pos[1],pos[0]+c-a,pos[1]+d-b),mask)

def metal(d,box,fill=94,on=False):
    x,y,r,b=box
    d.rectangle(box,fill=fill,outline=95)
    a,h,l=(242,210,247) if on else (151,145,155)
    d.rectangle((x+1,y+1,r-1,b-1),outline=l)
    d.line((x+1,b-2,x+1,y+1,r-1,y+1),a)
    d.line((x+2,y+2,r-2,y+2),h)
    d.line((x+2,b-2,r-2,b-2),93)
    for X in (x+3,r-3):
        for Y in (y+3,b-3):
            d.point((X,Y),241);d.point((X,Y+1),95)
def inner(d,box,on=False):
    x,y,r,b=box
    d.rectangle(box,94,245 if on else 152)
    d.line((x+1,y+1,x+1,b-1),211 if on else 90)
    d.line((x+3,b-1,r-1,b-1),93)
def brass(d,x,y):
    d.polygon([(x-4,y),(x,y-4),(x+4,y),(x,y+4)],fill=244,outline=95)
    d.line((x-2,y,x,y-2,x+2,y),210)
    d.point((x,y+1),243)
def blank(size,c=94):
    p=Image.new('P',size,c);p.putpalette(PAL);return p

# Ordered from deep shade to direct light in the original steel.pal.
IRON=(95,94,93,92,155,154,153,152,151,150,149,148,147,146,145,144,48,208)
BRONZE=(95,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,50,208)
SEA=(95,94,93,92,91,90,89,88,87,86,85,84,83,82,81,80,48,208)
GOLD=(95,31,104,103,102,101,100,99,98,244,243,242,241,240,211,210,209,208)

# Prevent quantization from assigning reserved palette slots to new pixels.
RESERVED=set(range(16))|set(range(224,240))|{124,255}
STATIC=blank((1,1))
STATIC.putpalette(bytes(channel for i,c in enumerate(COLORS)
                        for channel in (COLORS[95] if i in RESERVED else c)))
SAFE_INDEX=[95 if i in RESERVED else i for i in range(256)]
KEEP_SLOT=[255 if i in RESERVED else 0 for i in range(256)]

def enamel(p,style='city'):
    # Average the original dither in colour. Keep fine type, window frames
    # and dark sprite contours sharper than broad areas of grass and cloud.
    rgb=p.convert('RGB')
    mix={'city':.55, 'sky':.29, 'desk':.36, 'works':.30, 'interior':.45}[style]
    near=rgb.filter(ImageFilter.BoxBlur(1))
    contrast=ImageChops.difference(rgb,near).convert('L')
    weight=contrast.point(lambda d: mix*max(0,255-4*d))
    smooth=Image.composite(near,rgb,weight)
    # Lift midtones without clipping snow or washing out black outlines.
    if style=='interior':
        # Compress highlights behind live text with one exposure per pixel,
        # keeping the original hue instead of clipping each channel.
        exposure=smooth.convert('L').point(lambda v: 255/(1+v/92))
        smooth=ImageChops.multiply(smooth,exposure.convert('RGB'))
        curve=[round(1.7*v) for v in range(256)]
    else:
        gain=1.23 if style=='works' else 1.04 if style=='sky' else 1.15
        curve=[round(v*(gain-(gain-1)*v/255)) for v in range(256)]
    rgb=smooth.point(curve*3)
    out=rgb.quantize(palette=STATIC,dither=Image.Dither.NONE).point(SAFE_INDEX)
    out.putpalette(PAL)
    out.paste(p,mask=p.point(KEEP_SLOT,'L'))
    return out

def insignia(d,x,y,ink=241):
    for side in (-1,1):
        for j in range(4):
            a=x+side*13; b=x+side*(43-j*6); v=y-8+j*4
            d.polygon([(a,v),(b,v-4),(b-side*4,v-1),(a,v+2)],fill=ink if j<2 else 245)
    for j in range(12):
        a=j*pi/6
        d.line((x+round(9*cos(a)),y+round(9*sin(a)),x+round(13*cos(a)),y+round(13*sin(a))),ink,3)
    for r,c in ((10,ink),(8,94),(6,245),(5,94)):
        d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    brass(d,x,y)

def lantern(p,x,y):
    # Cast a low pool of warm light on the cobbles, leaving roads visible.
    d=ImageDraw.Draw(p)
    for cx,cy,w,h in ((x,y,17,7),(x,y-18,13,13)):
        mask=Image.radial_gradient('L').resize((2*w+1,2*h+1)).point(lambda v:max(0,180-v*2))
        tile=p.crop((cx-w,cy-h,cx+w+1,cy+h+1))
        lit=palette_map(tile,[29,28,101,99,98,244,241,240,210,209],160)
        tile.paste(lit,mask=mask.point(lambda v:255 if v>44 else 0))
        p.paste(tile,(cx-w,cy-h))
    d.line((x,y,x+7,y+3),31,2)
    d.rectangle((x-2,y-2,x+2,y),95,154)
    d.line((x,y-16,x,y-2),95,3)
    d.line((x-1,y-15,x-1,y-5),244)
    d.rectangle((x-3,y-20,x+3,y-15),95,31)
    d.rectangle((x-2,y-20,x+2,y-16),210,213)
    d.line((x,y-19,x,y-17),208)
    d.polygon([(x-4,y-21),(x,y-24),(x+4,y-21)],fill=95)
    d.line((x-3,y-22,x,y-24),241)

def forum(p):
    out=enamel(p)
    d=ImageDraw.Draw(out)
    # Draw short reflections within existing waterways only.
    sea=p.point([255 if b>r+21 and b>g+17 else 0 for r,g,b in COLORS],'L')
    for i in range(8000):
        x=(i*527+61)%1275;y=(i*131+i//17)%480
        if sea.getpixel((x,y)) and sea.getpixel((x+4,y)):
            d.line((x,y,x+1+i%4,y),86 if i%5 else 84)
    # Isometric bridge bollards, warm rail lights, and the two lift towers.
    for x,y in ((54,266),(98,292),(408,354),(447,375),(879,263),(925,284),
                (1096,109),(1140,130),(491,216),(639,144),(810,161),(972,174),
                (1040,331),(738,362),(1164,289),(528,58),(116,197)):
        lantern(out,x,y)
    for x,y in ((197,19),(191,190)):
        d.line((x,y,x,y-16),31,2)
        d.polygon([(x,y-15),(x+8,y-14),(x+18,y-17),(x+16,y-9),(x+8,y-6),(x,y-8)],fill=138,outline=95)
        d.line((x+1,y-14,x+8,y-13,x+16,y-16),70)
        d.line((x+2,y-10,x+8,y-9,x+15,y-12),242)
        d.point((x,y-17),210)
    return out

def building(i,p):
    return enamel(p,'works')
def title_plate(p):
    d=ImageDraw.Draw(p)
    # A clipped instrument bezel in the unused sky above the open logbook.
    d.polygon([(15,21),(25,13),(297,13),(307,21),(307,92),(298,100),
               (25,100),(15,92)],fill=94,outline=92)
    d.line((19,34,27,26,295,26,303,34),92)
    d.line((19,82,27,90,295,90,303,82),92)
    for x in range(10,320,10):
        v=7 if x%50==0 else 3
        d.line((x,7,x,7+v),91)
    for x in (15,307):
        d.line((x,22,x,93),245)
        for y in (22,93):brass(d,x,y)
    for a,b in ((25,110),(212,297)):
        d.line((a,26,b,26),242)
        d.line((a+6,28,b-6,28),246)
        d.line((a,91,b,91),245)
    insignia(d,161,25)
    label(p,161,62,'강 철 제 국',42,244)
    label(p,161,60,'강 철 제 국',42,208)
    label(p,161,91,'R E W O R K',13,240,True)

def palette_map(p,tones,peak=180):
    return p.point([tones[min(len(tones)-1,((r*3+g*6+b)*len(tones))//(10*peak))] for r,g,b in COLORS])
def shade(p,mode='iron'):
    shades={'iron':[95,94,93,92,155,154,153,151,149,147,145,144,208],
        'brass':[95,94,93,249,247,246,245,244,242,240,211,209,208],
        'marine':[95,94,93,92,91,90,89,87,85,83,81,80,208],
        'paper':[95,94,93,158,157,155,153,151,149,147,145,144,208]}
    return palette_map(p,shades[mode],210)
def mapart(p):
    w,h=p.size;out=blank(p.size)
    d=ImageDraw.Draw(out)
    # Faint coastlines and compass rose under the live messages.
    if w>=260:
        coast=[(0,15),(20,10),(48,14),(53,8),(69,10),(77,21),(70,28),
               (91,32),(112,23),(125,30),(114,38),(96,41),(81,51),
               (58,48),(54,63),(26,55),(19,41),(0,36)]
        for xx,yy in ((0,4),(140,-13),(97,49),(218,33)):
            d.polygon([(xx+x,yy+y) for x,y in coast],fill=93,outline=92)
    for x in range(0,w,16):d.line((x,0,x,h),93)
    for y in range(0,h,16):d.line((0,y,w,y),93)
    cx,cy=w-42,h//2
    for r in (18,24,27):
        d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=92)
    for j in range(32):
        a=j*pi/16
        u,v=cos(a),sin(a)
        d.line((cx+23*u,cy+23*v,cx+27*u,cy+27*v),91)
        if j%4:continue
        r=21 if j%8 else 33
        d.polygon([(cx+u*r,cy+v*r),(cx-4*v,cy+4*u),(cx,cy)],fill=91)
        d.polygon([(cx+u*r,cy+v*r),(cx+4*v,cy-4*u),(cx,cy)],fill=92)
    return out

def panel_menu(active=False):
    # The last two rows of the 48x24 sprite meet the first shortcut hitboxes.
    out=blank((48,24))
    metal(ImageDraw.Draw(out),(0,0,47,21),92 if active else 94,active)
    label(out,24,11,'메뉴',13,209 if active else 240)
    return out

def shortcut_panel(out):
    # Erase the original engraved MENU and horizontal rules beneath the
    # live controls. The top of this sprite is cut out around the button.
    d=ImageDraw.Draw(out)
    d.rectangle((514,8,636,119),93)
    d.line((514,118,635,118,635,8),155)
    d.line((514,119,636,119,636,8),95)
    for left,right in ((516,540),(595,632)):
        d.line((left,17,right,17),245)
        d.line((left,18,right,18),95)
    d.line((567,32,567,110),155)
    d.line((568,32,568,110),95)
    brass(d,568,71)
    # Native 32x15 controls (0x40a19c). The 31px highlighted HOME glyph
    # occupies the leftmost column, so keep both bevels outside the glyphs.
    for x in (525,579):
        for y in range(30,115,17):
            d.rectangle((x-1,y,x+32,y+14),94)
            d.line((x-1,y+13,x-1,y+2),154)
            d.line((x+32,y+2,x+32,y+14,x-1,y+14),95)
            d.line((x,y+14,x+31,y+14),91)
    out.paste(panel_menu(),(544,8))

def resources(k,i,p):
    w,h=p.size;x=w-1;y=h-1
    out=shade(p);d=ImageDraw.Draw(out)
    if k==132:
        if i<48:
            o=i%16
            rail=3 if i<16 else 6 if i<32 else 13
            if o<=4 or 8<=o<=12:
                side=0 if o<=4 else y
                for j,c in enumerate([95,151,243 if o%4==0 else 148,154,93,152,90,92,155,153,151,158,95][:rail]):
                    Y=abs(side-j);d.line((0,Y,x,Y),c)
            if o%4==0 and o in (0,4,8,12):
                bx=0 if o in (0,12) else x;by=0 if o in (0,4) else y
                d.line((abs(bx-1),by,abs(bx-1),abs(by-rail)),241)
                d.line((bx,abs(by-1),abs(bx-rail),abs(by-1)),241)
                if rail>3:brass(d,abs(bx-rail//2),abs(by-rail//2))
            if 5<=o<=7 or o>=13:
                bx=x if o<=7 else 0
                for j,c in enumerate([95,150,148,154,93,152,90,92,155,153,151,158,95][:rail]):
                    d.line((abs(bx-j),0,abs(bx-j),y),c)
        elif 48<=i<58:out=shade(p,'brass' if i!=57 else 'marine')
        elif i in (58,59,60,61,72,73,74,75):
            metal(d,(0,0,x,y),93,i%2==1)
            cx,cy=w//2,h//2
            u,v={58:(0,-1),60:(0,1),72:(-1,0),74:(1,0)}[i&~1]
            d.polygon([(cx+u*4,cy+v*4),(cx-2*u-4*v,cy-2*v-4*u),(cx-2*u+4*v,cy-2*v+4*u)],fill=209 if i%2 else 241)
        elif i in (87,88):
            out=mapart(p);d=ImageDraw.Draw(out)
            for c in range(5,w-10,31):
                for z in range(5,h-10,31):
                    if c+30>=w or z+30>=h:continue
                    d.rectangle((c,z,c+30,z+30),outline=92)
                    d.line((c+1,z+6,c+1,z+1,c+6,z+1),151)
                    d.line((c+25,z+29,c+29,z+29,c+29,z+25),91)
            metal(d,(0,0,x,y),None)
        elif i in (89,90):out=shade(p,'brass')
        elif i in (86,91,92,93,94):
            metal(d,(0,0,x,y),None)
            for q in range(6,w-8,40):d.line((q,3,q+9,3),243)
            if i in (91,92,93):
                # Preserve the game's bitmap labels, highlight their bright ink.
                ink=p.point([208 if r+g+b>=404 else 240 if r>190 and g>100 else 0 for r,g,b in COLORS])
                out.paste(ink,mask=ink.point([0]+[255]*255,'L'))
            elif i==94:
                d.rectangle((25,2,x-25,13),93)
                label(out,w//2,8,"환 경 설 정",12,240)
                for z in (52,79,106,133):
                    d.line((21,z,26,z),241)
            elif i==86:
                d.line((86,6,86,y-6),243)
                d.line((92,26,x-12,26),244)
        elif 62<=i<=85:out=shade(p,'marine')
    elif k==168:
        if i==0:
            metal(d,(0,0,639,122),None)
            d.rectangle((127,25,191,102),94)
            out.paste(mapart(blank((286,83))),(214,22))
            for x0,x1 in [(6,119),(128,190),(213,499)]:
                for yy in (6,113):
                    d.line((x0,yy,x1,yy),154)
                    d.line((x0+1,yy+1,x1,yy+1),92)
                    d.line((x0+4,yy,x0+14,yy),241)
            for xx in (123,201,508):
                d.rectangle((xx-3,4,xx+3,118),93,155)
                d.line((xx-1,7,xx-1,115),151)
                for yy in (12,110):brass(d,xx,yy)
            for xx,yy in [(65,11),(65,111),(8,62),(120,62)]:brass(d,xx,yy)
            emblem=shade(p.crop((143,50,184,84)),'brass')
            out.paste(emblem,(143,50))
            shortcut_panel(out)
            d.line((137,77,182,77),92)
        elif i<=2:out=panel_menu(i==2)
        elif i<=22:out=shade(p,'brass' if i%2==0 else 'iron')
        elif i<=30:out=shade(p,'brass' if i%2==0 else 'marine')
        elif i==39:out=mapart(p)
        elif i in (32,33,34,35,36,37,38):
            out=p.point([95 if max(c)<30 else (129 if i in (33,35) else 81 if i in (36,38) else 178 if i in (32,34) else 84) for c in COLORS])
        elif i in (40,41,42,43,44,45,46):out=enamel(p,'works')
    elif k==169:
        if i<=5:
            metal(d,(0,0,x,y),94,True)
            for j in range(6,65,8):d.line((j,6,j+3,6),90)
            label(out,35,28,'준비' if i==5 else str(i+1),17 if i==5 else 31,209,False if i==5 else True)
            d.line((18,46,51,46),245)
        elif i<=13:out=blank(p.size,[241,241,83,83,245,245,147,210][i-6])
        elif i in (14,15):out=shade(p,'brass')
        else:out=shade(p,'paper')
    return out

def patch_ui(b,pe):
    stats={}
    for typ in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if str(typ.name)!='SPRITE':continue
        for e in typ.directory.entries:
            ident=e.id
            assert ident in (132,168,169)
            meta=e.directory.entries[0].data.struct
            lo=pe.get_offset_from_rva(meta.OffsetToData);end=lo+meta.Size
            src=bytes(b[lo:end])
            new=recolor(src,lambda i,p:resources(ident,i,p))
            assert len(src)==len(new) and src!=new
            b[lo:end]=new;stats[str(ident)]=struct.unpack_from('<I',src,4)[0]
    assert stats=={'132':97,'168':47,'169':20}
    return stats

def rules(d,w,h,accent=241):
    d.rectangle((0,0,w-1,h-1),outline=95)
    d.rectangle((1,1,w-2,h-2),outline=152)
    d.rectangle((2,2,w-3,h-3),outline=94)
    for x,u in ((5,1),(w-6,-1)):
        for y,v in ((5,1),(h-6,-1)):
            d.line((x+u*27,y,x,y,x,y+v*23),accent)
            for i in range(3):
                d.line((x+u*(34+i*5),y+2*v,x+u*(37+i*5),y-v),246)
            d.point((x+u*3,y+v*3),210)

def home(i,p):
    if i:
        if i==3:return blank(p.size,210)
        return shade(p,'brass')
    # Keep the title, studio credit, and native menu space exactly registered.
    base=enamel(p,'works')
    flame=p.point([255 if r>g*1.25 and r>118 else 0 for r,g,b in COLORS],'L')
    base.paste(p,mask=flame)
    base.paste(p.crop((158,453,490,477)),(158,453))
    d=ImageDraw.Draw(base)
    rules(d,640,480)
    d.line((93,243,547,243),95);d.line((96,244,544,244),242)
    d.polygon([(217,233),(423,233),(411,256),(229,256)],fill=94,outline=241)
    label(base,320,244,'R  E  W  O  R  K',15,209,True)
    for x in [201,439]:brass(d,x,244)
    return base

def slot(slot,selected=False):
    out=blank((416,32))
    d=ImageDraw.Draw(out)
    metal(d,(0,0,415,31),92 if selected else 94,selected)
    d.rectangle((5,5,78,26),91 if selected else 93)
    d.line((80,5,80,26),210 if selected else 246)
    label(out,42,15,'기록  %02d'%slot,13,209 if selected else 144)
    return out

def back(selected=False):
    out=blank((200,24))
    metal(ImageDraw.Draw(out),(0,0,199,23),93,selected)
    label(out,100,12,'처음으로 돌아가기',13,209 if selected else 144)
    return out

def continuation(i,p):
    if i:
        n=i-7 if i>7 else i
        return back(i>7) if n==7 else slot(n,i>7)
    out=enamel(p,'interior')
    d=ImageDraw.Draw(out);rules(d,640,480)
    metal(d,(92,44,544,415),94,True)
    out.paste(mapart(blank((440,354))),(98,53))
    d.rectangle((95,47,541,412),outline=92)
    label(out,320,79,'작 전 기 록',24,209)
    d.line((106,104,528,104),245)
    # The live rows begin at y=120 (0x442408) with a 40-pixel pitch.
    for j in range(6):out.paste(slot(j+1),(104,120+j*40))
    out.paste(back(),(248,376))
    for x in (163,471):insignia(d,x,78)
    return out

def department(d,x,y,kind):
    """Small department symbols in the six industrial appointment slots."""
    def line(*pts,c=240,w=2):
        d.line([(x+u,y+v) for u,v in pts],fill=c,width=w)
    bright=209
    if kind==0:
        d.polygon([(x+a,y+b) for a,b in ((0,-14),(-2,-10),(-2,-4),(-14,2),(-14,5),
                   (-2,2),(-1,9),(-5,11),(-5,13),(0,12),(5,13),(5,11),(1,9),(2,2),
                   (14,5),(14,2),(2,-4),(2,-10))],fill=240)
        line((0,-9),(0,6),c=bright,w=1)
    elif kind==1:
        d.rounded_rectangle((x-14,y+1,x+14,y+10),radius=5,outline=240,width=2)
        d.rectangle((x-8,y-6,x+4,y),fill=240)
        line((1,-5),(14,-8),c=bright,w=3)
        for q in (-7,0,7):d.ellipse((x+q-2,y+4,x+q+2,y+7),fill=bright)
    elif kind==2:
        for j in (-9,-2,5):
            line((-10,j),(0,j+5),(10,j),w=3,c=bright if j==-9 else 240)
    elif kind==3:
        for u in (-1,1):
            line((-10*u,10),(11*u,-11),c=bright,w=3)
            line((-10*u,2),(-2*u,10),w=3)
            line((-12*u,12),(-6*u,6),c=242)
    elif kind==4:
        line((-6,-12),(6,-12),c=bright)
        for u in (-1,1):
            line((3*u,-12),(3*u,-4),(11*u,10),(0,10))
        line((-5,2),(5,2),c=bright)
        line((-6,5),(6,5))
        line((-8,7),(8,7))
    else:
        line((-8,12),(-8,-12),(-2,-12),(-2,12))
        line((-13,-6),(13,-6),(8,-10),(-11,-10),(-13,-6))
        line((9,-5),(9,4),c=bright,w=1)
        d.rectangle((x+5,y+4,x+12,y+9),fill=bright)
        line((-12,12),(2,12))

def location(n,i,p):
    w,h=p.size
    if n=='startup':return home(i,p)
    if n=='continue':return continuation(i,p)
    if n=='concert':
        out=p.copy()
        curtain=palette_map(p,[95,94,93,91,89,86,84,82,80,208],148)
        out.paste(curtain,mask=p.point([255 if b>r*1.4 and b>g*1.2 else 0 for r,g,b in COLORS],'L'))
        d=ImageDraw.Draw(out)
        metal(d,(94,110,543,147),93)
        label(out,318,129,'포 룸    순 회    공 연',16,209)
        for x in (135,159,183,454,478,502):brass(d,x,128)
        return out
    if n=='puzzle':return shade(p,'marine')
    if n=='poker':
        out=palette_map(p,[95,94,93,92,91,90,88,85,82,144,208],208)
        d=ImageDraw.Draw(out)
        for j in range(4):metal(d,(19,21+j*120,95,100+j*120),None)
        for j in range(3):
            y=151+j*79
            metal(d,(522,y,631,y+66),None)
            out.paste(p.crop((529,y+5,626,y+29)),(529,y+5))
        rules(d,w,h);return out
    # Set the panel's visual density by department. Keep the illustrated
    # industrial scenery legible without competing with live data.
    group=SCREENS.index(n)
    cool=n in ('항공기상점','항공군단배경','공항배경','항공기공장배경','연구소배경','정비창배경')
    warm=n in ('의뢰배경','용병조합','아이템상점','교역소','창고배경','건축사무소배경')
    accent=81 if cool else 241 if warm else 145
    out=enamel(p,'interior')
    d=ImageDraw.Draw(out)
    if n=='관청배경':
        for j in range(4):
            for k in range(6):
                x,y=138+80*k,12+j*87
                metal(d,(x,y,x+78,y+64),94,j==3)
                inner(d,(x+4,y+4,x+74,y+60),j==3)
                for r in (18,22):
                    d.ellipse((x+39-r,y+32-r,x+39+r,y+32+r),outline=92 if j<3 else 104)
                for side in (-1,1):
                    a=x+39+side*30
                    d.line((a,y+20,a,y+43),92 if j<3 else 103)
                d.rectangle((x,y+66,x+78,y+83),94)
        # Stamp only the emblems and captions, leaving the left player column free.
        ink=p.point([209 if sum(c)>480 else 144 for c in COLORS])
        mask=p.point([255 if sum(c)>340 else 0 for c in COLORS],'L')
        ImageDraw.Draw(mask).rectangle((0,0,135,h),0)
        ImageDraw.Draw(mask).rectangle((136,273,w,337),0)
        out.paste(ink,mask=mask)
        for k in range(6):department(d,177+80*k,305,k)
    rules(d,w,h,accent)
    for xx in (w//2-58,w//2+58):
        for j in range(-8,9):
            x=xx+4*j
            d.line((x,3,x,5 if j%4==0 else 3),accent if j%4==0 else 152)
    for j in range(6):
        x=w//2-22+8*j
        d.line((x,3,x+4,3),accent if (group+1)&(1<<j) else 92)
    return out

def screens():
    pack={}
    for arc in ('Data','Bg','MiniGame'):
        b=(SRC/(arc+'.pak')).read_bytes()
        for n,fl,pos,sz,raw in entries(b):
            if n not in SCENE_FILES:continue
            data=decode(b[pos:pos+sz]) if fl else b[pos:pos+sz]
            assert len(data)==raw
            pack[n]=recolor(data,lambda i,p:location(n[:-4],i,p))
    assert set(pack)==SCENE_FILES
    pack.update(interface_maps())
    return pack

WORLD_MAPS={'아시레마.map','포룸만.map','필드만.map'}
MAP_UI={'시작메뉴.map','주점.map','청산.map','파산.map','게임오버.map','고대유적.map',
        '포룸.map','불타는포룸.map'}|WORLD_MAPS
def menu_object(k,i,p):
    x,y,width,caption=((122,138,126,"불러오기"),(31,92,60,"종료"),(78,106,132,"오프닝 보기"),(55,87,108,"새 게임"))[k]
    out=enamel(p,'desk');d=ImageDraw.Draw(out)
    metal(d,(x-width//2,y-12,x+width//2-1,y+11),92 if i>1 else 94,i>=2)
    if k!=1:
        for j in (-1,1):brass(d,x+j*(width//2-11),y)
    label(out,x,y,caption,14,209 if i>1 else 240)
    return out

def map_screen(n,source):
    assert source[:4]==b'MAP*'
    out=bytearray(source)
    if n in WORLD_MAPS or n=='포룸.map':
        if n in WORLD_MAPS:
            assert struct.unpack_from('<5I',source,4)==(240,270,32,32,2422)
            # The tile indices and walk grid occupy the first 194464 bytes.
            begin=64+240*270*3
            end=begin+2422*32*32
            # Pad each tile vertically so filtering adjacent tiles can't create seams.
            tiles=Image.frombytes('P',(32,2422*32),bytes(source[begin:end]))
            tiles.putpalette(PAL)
            padded=blank((32,2422*44))
            for i in range(2422):
                tile=tiles.crop((0,i*32,32,i*32+32))
                padded.paste(tile,(0,i*44+6))
                for y in (0,31):
                    edge=tile.crop((0,y,32,y+1)).resize((32,6))
                    padded.paste(edge,(0,i*44+(38 if y else 0)))
            pixels=enamel(padded).tobytes()
            out[begin:end]=b''.join(pixels[i:i+1024] for i in range(192,len(pixels),44*32))
        else:
            assert struct.unpack_from('<5I',source,4)==(1,1,1280,480,1)
            end=67+1280*480
            p=Image.frombytes('P',(1280,480),bytes(source[67:end]));p.putpalette(PAL)
            out[67:end]=forum(p).tobytes()
        blocks=[m.start()+end for m in re.finditer(b'_RLE',source[end:])]
        assert len(blocks)==struct.unpack_from('<I',source,40)[0]
        for a,b in zip(blocks,blocks[1:]+[len(source)]):
            out[a:b]=recolor(source[a:b],building)
        return out
    assert struct.unpack_from('<5I',source,4)==(1,1,640,480,1)
    p=Image.frombytes('P',(640,480),bytes(source[67:307267]));p.putpalette(PAL)
    if n=='시작메뉴.map':
        # Artwork is stored inside four .map animations. Never move object
        # bounds or the script's action links when replacing their artwork.
        blocks=[m.start() for m in re.finditer(b'_RLE',source)]
        assert len(blocks)==4
        for k,(a,b) in enumerate(zip(blocks,blocks[1:]+[len(source)])):
            out[a:b]=recolor(source[a:b],lambda i,q:menu_object(k,i,q))
        p=enamel(p,'desk')
        title_plate(p)
    elif n=='불타는포룸.map':
        p=enamel(p,'desk')
        d=ImageDraw.Draw(p)
        for i in range(145):
            x=(137*i+57)%640; y=(i*i*31+93*i+17)%430
            if p.getpixel((x,y)) in (95,94,93,92,31,30,29,28,27):
                d.line((x,y,x+1,y-1-i%3),[213,214,215][i%3])
                d.point((x,y),210)
    elif n=='주점.map':
        # Keep the patrons' sprite positions, lighting and counter unobscured.
        p=enamel(p,'desk')
        d=ImageDraw.Draw(p)
        metal(d,(12,10,113,37),94,True)
        label(p,62,23,'주   점',16,209)
        for x in (23,102):brass(d,x,23)
    elif n=='고대유적.map':
        p=mapart(p)
        d=ImageDraw.Draw(p)
        for j in range(5):
            r=50+25*j
            d.ellipse((320-r,240-r,320+r,240+r),outline=90 if j%2 else 151)
        for x,y in [(320,90),(320,390),(170,240),(470,240)]:brass(d,x,y)
        label(p,320,240,'고 대 유 적',28,210)
        rules(d,640,480)
    else:
        p=enamel(p,'works')
        d=ImageDraw.Draw(p);rules(d,640,480)
        title={'청산.map':'부채 청산','파산.map':'파산 선고','게임오버.map':'작전 종료'}[n]
        metal(d,(225,418,415,452),94,True)
        label(p,320,434,title,17,209)
    out[67:307267]=p.tobytes()
    return out

def interface_maps():
    b=(SRC/'Map.pak').read_bytes();pack={}
    for n,fl,pos,sz,raw in entries(b):
        if n not in MAP_UI:continue
        data=decode(b[pos:pos+sz]) if fl else b[pos:pos+sz]
        assert len(data)==raw
        pack[n]=map_screen(n,data)
    assert set(pack)==MAP_UI
    return pack
