"""Draw original 20x20 and 32x32 trade sprites in the native steel.pal colour indices."""
from PIL import Image, ImageDraw
from pathlib import Path

def catalogue(size):
    icons=[]
    ink,cream,white,gold=1,209,160,211
    # Each size has its own pixel grid. Keep fine lines one ink dot wide.
    def xy(v):return round((v-9.5)*(size-3)/19+(size-1)/2)
    def pts(*points):return tuple(map(xy,points))
    def start():
        nonlocal d
        im=Image.new("L",(size,size))
        icons.append(im)
        d=ImageDraw.Draw(im)
    d=None
    def l(*points,c=white,w=1):d.line(pts(*points),fill=c,width=1+round((w-1)*size/20))
    def r(x,y,u,v,c,b=None):d.rectangle(pts(x,y,u,v),fill=c,outline=b)
    def p(c,*points,b=None):d.polygon(pts(*points),fill=c,outline=b)
    def e(x,y,u,v,c,b=None):d.ellipse(pts(x,y,u,v),fill=c,outline=b)
    def dot(x,y,c):d.point(pts(x,y),c)
    def glint(x,y):
        if size<32:dot(x,y,160);return
        stars.append((len(icons)-1,xy(x),xy(y)))
    stars=[]
    def sack(c):
        p(99,4,4,15,4,15,9,18,13,16,18,3,18,1,13,4,9,b=ink)
        p(19,5,6,13,6,12,10,15,14,13,16,4,16,3,13,6,9)
        e(3,2,16,8,240,102);e(4,3,15,7,c)
        l(5,10,14,10,c=102);l(4,11,12,11,c=65)
        l(6,12,5,14,c=192);l(11,12,13,15,c=98)
    # 0 silk, two overlapping bolts with gilt borders
    start()
    for x,y,a,b,h in [(2,3,115,111,107),(4,8,140,136,125)]:
        p(a,x,y+4,x+9,y,x+13,y+2,x+13,y+7,x+4,y+10,x,y+8,b=ink)
        p(b,x+1,y+4,x+9,y+1,x+12,y+2,x+3,y+6)
        l(x+2,y+4,x+9,y+1,c=h);l(x+5,y+7,x+12,y+4,c=gold)
        e(x,y+4,x+5,y+9,b,ink);e(x+1,y+5,x+4,y+8,h);e(x+2,y+6,x+3,y+7,a)
        l(x+7,y+2,x+10,y+4,x+10,y+7,c=cream)
    # 1 spices with two red peppers
    start();sack(215)
    for x,y in [(7,4),(10,3),(13,5),(9,6),(5,5)]:dot(x,y,cream)
    p(129,7,17,10,13,15,9,17,12,14,15,b=133);l(9,16,14,12,c=67)
    l(15,10,17,9,18,7,c=33)
    # 2 tea leaves
    start()
    p(37,10,15,5,12,2,8,2,3,8,5,11,10,b=43)
    p(33,3,4,7,6,9,10,5,8)
    p(36,9,15,10,7,13,4,18,2,17,10,15,14,b=42)
    p(32,10,13,12,7,17,3,14,10)
    l(16,5,11,12,7,18,c=192);l(4,6,10,13,c=38)
    l(14,8,16,8,c=38);l(13,11,16,11,c=38);l(12,10,12,7,c=38)
    # 3 decorated porcelain
    start()
    p(106,6,2,13,2,12,6,16,10,16,14,13,18,6,18,3,14,3,10,7,6,b=ink)
    p(109,11,4,11,7,15,10,15,14,12,17,9,17,12,13,12,10)
    r(6,1,13,3,113);l(6,1,13,1,c=160);l(7,6,12,6,c=114)
    l(4,10,15,10,c=112);l(5,15,14,15,c=113);l(6,17,13,17,c=115)
    for x in (5,9,13):l(x-1,12,x,11,x+2,13,c=114)
    l(5,11,5,13,c=white)
    # 4 indigo dye jar and dripping brush
    start();e(2,6,16,18,115,ink);e(3,7,13,16,112)
    e(2,5,16,11,107,115);e(4,6,14,10,117)
    l(9,8,16,1,c=99,w=3);l(9,7,15,1,c=240)
    e(6,8,10,11,110);l(6,10,6,14,c=107);l(4,12,5,14,c=160)
    r(12,11,13,15,114)
    # 5 fur pelt
    start()
    for c,dx in [(102,0),(97,1)]:
        p(c,2+dx,4,6,2,8,5,12,5,15,2,18-dx,4,15,8,14,12,18-dx,16,15,18,12,15,7,15,4,18,2+dx,16,5,12,5,8,b=102)
    p(18,6,5,9,7,14,5,12,9,13,14,9,13,6,14,7,10)
    l(8,7,9,10,10,8,10,13,c=50);l(4,5,6,8,c=240);l(13,5,15,4,c=240)
    # 6 blue glass with stem
    start();p(86,3,2,16,2,15,9,11,13,8,13,4,9,b=80)
    p(88,5,5,14,5,13,9,10,11,7,10);p(109,5,5,11,5,9,10,7,9)
    l(4,2,15,2,c=white);l(6,4,7,8,c=white)
    l(9,12,9,16,c=106,w=2);e(5,16,14,18,81,145);l(7,16,11,16,c=white);glint(15,5)
    # 7 pocket watch
    start();e(7,0,12,5,93,211);r(8,3,11,5,213)
    e(2,4,17,19,214,102);e(3,4,16,17,cream,210);e(4,5,15,16,48,247)
    for x,y in [(9,6),(9,15),(5,11),(14,11)]:dot(x,y,102)
    l(9,7,9,11,12,12,c=95);dot(9,11,129);glint(4,6)
    # 8 wine, label and grape cluster
    start();r(6,1,9,7,40,ink);r(6,1,9,3,136);e(3,5,12,14,40,ink)
    r(3,9,12,18,40,ink);r(4,8,11,16,41);l(5,7,5,16,c=36)
    r(4,10,11,14,192,240);r(6,11,9,13,138)
    for x,y in [(11,10),(14,10),(13,13),(16,13),(14,16)]:
        e(x-1,y-1,x+2,y+2,138,140);dot(x,y,125)
    l(12,7,14,8,17,7,c=32)
    # 9 salt crystals in a wooden bowl
    start();p(145,2,12,5,8,6,8,9,3,11,4,16,10,18,12,b=153)
    p(48,3,11,7,7,9,4,11,9,14,11);l(5,10,8,7,c=white)
    for x,y in [(4,6),(13,4),(16,8),(10,9)]:r(x,y,x+1,y+1,160)
    p(100,1,11,18,11,16,16,13,18,6,18,3,16,b=ink)
    l(2,12,17,12,c=240);l(4,14,14,15,c=97);l(6,16,11,16,c=19)
    # 10 coffee beans
    start()
    for x,y in [(3,2),(10,2),(7,9)]:
        e(x-1,y,x+6,y+8,102,31);e(x,y+1,x+5,y+6,73)
        l(x+1,y+7,x+3,y+4,x+2,y+3,x+4,y+1,c=103)
        l(x,y+4,x+1,y+2,x+2,y+2,c=68);l(x+4,y+5,x+5,y+4,c=98)
    # 11 green oil, handle and olive sprig
    start();e(10,6,18,13,93,36);r(6,1,10,7,37,41);r(6,1,10,2,240)
    e(2,6,14,18,38,42);e(3,7,12,16,35);p(212,4,11,12,11,11,16,6,16)
    l(5,9,4,11,5,14,c=cream);l(7,3,7,6,c=192)
    l(12,18,17,11,c=32);e(13,13,16,16,41,36);dot(14,14,32)
    # 12 wool, yarn wrapped around needles
    start()
    for x in (9,14):l(x,2,x-5,16,c=245,w=2);e(x-1,1,x+1,3,211)
    e(2,5,16,18,195,101);e(3,5,14,16,49)
    for i in range(4):
        l(3+i,9-i,6+i*2,12-i,11+i,15-i,c=22)
        l(4+i*2,15,9+i*2,10,c=194)
    l(10,16,13,18,17,17,18,15,c=50)
    # 13 black-lipped oyster and pearl
    start();p(164,1,9,3,4,9,2,15,4,18,9,14,15,6,15,b=176)
    for x in (3,6,9,12,15):l(x,5,9,14,c=179)
    e(1,10,18,17,182,147);e(3,11,16,15,186);e(6,7,13,14,107,178)
    e(7,7,12,12,161);e(8,8,10,10,160);glint(15,6)
    # 14 silver bullion
    start()
    for x,y in [(2,11),(9,11),(6,5)]:
        p(148,x,y+3,x+4,y,x+8,y,x+9,y+4,x+5,y+6,x-1,y+6,b=155)
        p(160,x,y+3,x+4,y+1,x+7,y+1,x+4,y+3)
        l(x,y+4,x+4,y+4,c=144);l(x+5,y+4,x+8,y+2,c=151)
    glint(12,4)
    # 15 gunpowder keg
    start();e(3,5,15,18,100,31);r(3,6,15,16,99,31)
    for x in (5,8,12):l(x,6,x,16,c=101)
    e(3,3,15,8,101,19);e(5,4,13,6,29)
    for y in (8,14):r(3,y,15,y+1,149);l(4,y,10,y,c=144)
    l(10,5,11,2,14,2,16,4,c=240);glint(16,4);dot(16,5,127)
    p(210,9,9,11,11,9,13,7,11)
    # 16 compass rose
    start();e(1,1,18,18,245,102);e(2,2,17,17,93,211);e(4,4,15,15,89,98)
    for a in (3,16):dot(10,a,cream);dot(a,10,cream)
    p(127,15,4,11,11,8,8);p(160,4,15,8,8,11,11);dot(9,9,gold);glint(4,4)
    # 17 tied medicinal herbs
    start()
    for x,y in [(2,6),(5,3),(10,2),(15,4),(18,7)]:
        l(8,18,x,y,c=37);e(x-2,y,x+1,y+4,36,39);l(x,y,x-1,y+2,c=32)
    l(6,11,12,13,c=211,w=2);l(7,14,12,12,c=136);e(10,7,12,9,127)
    # 18 perfume atomizer
    start();r(7,4,12,8,214);e(7,1,12,4,211,248);l(8,2,11,2,c=white)
    p(137,5,7,14,7,17,11,15,17,4,17,2,11,b=163)
    p(125,6,8,12,8,10,15,6,15,4,11)
    l(5,10,6,9,10,9,c=white);r(7,11,12,14,cream,241);glint(16,6)
    # 19 bundles of cane
    start()
    for x in (2,6,10):
        l(x,17,x+5,4,c=43,w=4);l(x,17,x+5,4,c=36,w=3)
        l(x,17,x+5,4,c=193)
        for y in (7,11,15):l(x+(17-y)//3-1,y,x+(17-y)//3+1,y+1,c=40)
        e(x+4,2,x+7,5,cream,38)
    l(3,10,14,14,c=214,w=2);l(4,9,14,13,c=gold)
    # 20 ebony logs
    start()
    for x,y in [(10,4),(4,7),(6,2)]:
        p(30,x,y,x+5,y+1,x+1,y+10,x-4,y+9,b=95)
        l(x+1,y+1,x-2,y+8,c=26);l(x+4,y+2,x+1,y+7,c=155)
        e(x-4,y+7,x+2,y+12,98,30);e(x-3,y+8,x+1,y+11,29,23);dot(x-1,y+9,98)
    # 21 snow quartz
    start()
    for x,y in [(4,7),(14,5),(9,1)]:
        p(112,x,y,x+3,y+4,x+2,16,x,18,x-3,16,x-3,y+4,b=113)
        p(108,x,y+1,x,y+6,x-2,15,x-2,y+4);p(160,x,y+1,x+2,y+4,x-2,y+4)
        l(x+1,y+6,x+1,14,c=110)
    glint(14,5);glint(5,10)
    # 22 blue steel ore with bright veins
    start();p(151,1,14,3,7,8,3,12,3,18,10,17,15,10,18,4,17,b=94)
    p(113,3,8,8,4,11,5,9,10,4,13);p(179,10,10,14,6,17,11,15,16)
    p(154,5,14,11,10,15,16,9,17);l(3,13,8,8,11,9,14,6,c=107)
    l(10,16,9,12,14,10,c=110);glint(8,6)
    # 23 enamel medal
    start();p(138,3,1,8,1,11,9,7,12,b=140);p(112,12,1,17,1,12,12,8,10,b=115)
    l(6,2,9,9,c=gold);l(14,2,11,9,c=cream)
    e(4,7,15,18,215,247);e(5,8,14,17,114,211)
    p(210,10,8,11,11,14,12,12,13,12,16,10,14,7,16,8,13,6,11,9,11)
    glint(6,9)
    # Add the fine chasing, stitches and facets that fit only in the wide panel.
    if size==32:
        def detail(i):
            nonlocal d
            d=ImageDraw.Draw(icons[i])
        detail(0)
        for x in range(16,26,3):d.line((x,25-(x-16)//2,x,23-(x-16)//2),fill=210)
        detail(2)
        for i in range(3):
            d.line((8+i*2,11+i*3,7+i*2,8+i*3),fill=37)
            d.line((19+i*2,18-i*3,24+i,16-i*3),fill=38)
        detail(3)
        for x in range(9,24,4):
            d.line((x-2,22,x,20,x+1,22),fill=113)
            d.point((x,18),fill=114)
        d.line((12,5,18,5),fill=109)
        glint(5,6)
        detail(5)
        for i in range(7):
            y=11+i
            d.line((10+(i%2),y,12+(i%2),y+3),fill=21 if i%2 else 96)
            d.line((22-i%2,y,20-i%2,y+3),fill=98 if i%2 else 21)
        detail(6)
        d.ellipse((6,3,25,7),fill=150,outline=161)
        d.line((7,5,13,5),fill=94)
        d.line((16,10,15,16),fill=144)
        d.line((20,10,18,15),fill=81)
        d.line((14,26,16,26),fill=160)
        detail(7)
        for x,y in [(11,12),(8,15),(8,22),(11,25),(19,25),(22,22),(22,15),(19,12)]:
            d.point((x,y),fill=102)
        d.line((14,9,16,9),fill=104)
        d.line((15,18,11,15),fill=129)
        d.line((17,20,21,21),fill=1)
        detail(8)
        d.line((11,8,11,14),fill=80)
        d.line((10,5,14,5),fill=138)
        d.line((8,19,14,19),fill=211)
        detail(11)
        d.line((14,7,14,11,19,15),fill=32)
        d.line((7,19,9,22),fill=160)
        detail(13)
        d.arc((11,12,21,22),30,160,fill=179)
        d.arc((12,12,20,20),170,240,fill=160)
        glint(3,3)
        detail(14)
        d.line((12,16,17,16,21,13),fill=165)
        d.line((6,26,11,26,14,23),fill=162)
        glint(4,9)
        detail(15)
        for x in (8,12,17,22):
            for y in (14,23):d.point((x,y),fill=161)
        d.point((15,18),fill=130)
        detail(16)
        for x,y in [(9,10),(16,8),(23,15),(22,22),(16,23),(8,16)]:
            d.point((x,y),fill=210)
        d.line((11,11,20,20),fill=241)
        d.ellipse((14,14,17,17),fill=211,outline=102)
        detail(18)
        d.rectangle((12,18,18,22),fill=211,outline=246)
        d.point((15,20),fill=139)
        detail(20)
        for x,y in [(10,6),(15,8),(21,11)]:
            d.line((x,y,x-3,y+7),fill=26)
        detail(23)
        d.ellipse((15,18,17,20),fill=130,outline=214)
        d.line((12,26,18,26),fill=210)
        glint(16,2)
    # Model the same stepped metal, ceramic and fabric ramps used by steel.pal.
    ramps=[
        [160,208,16,*range(17,32)], [208,192,*range(32,48)],
        [160,208,*range(48,62)], [160,208,*range(64,80)],
        [160,106,*range(80,96)], [208,16,18,20,*range(96,106)],
        [160,*range(106,120)], [160,*range(125,135)], [160,125,*range(136,144)],
        [160,161,*range(144,160)], [*range(160,175)], [160,106,*range(176,192)],
        [160,208,*range(192,207)], [160,*range(208,224)],
        [160,208,209,*range(240,255)]
    ]
    gradient={}
    for ramp in ramps:
        for i,c in enumerate(ramp):gradient.setdefault(c,(ramp,i))
    gradient[160]=([160,161,144,147,150,153],0)
    gradient[208]=([160,208,48,49,51,53],1)
    for no,im in enumerate(icons):
        # Cast a single dark pixel down/right. Fall off sharply at the rim.
        pixels=im.load()
        def source(x,y):
            return pixels[x,y] if 0<=x<size and 0<=y<size else 0
        out=Image.new('L',im.size)
        dst=out.load()
        metal=no in (6,7,13,14,16,18,21,22,23)
        for y in range(size):
            for x in range(size):
                c=pixels[x,y]
                if not c:
                    if any(source(x+i,y+j) for i,j in [(-1,-1),(0,-1),(-1,0),(0,1),(1,0)]):
                        dst[x,y]=1
                    continue
                if c==ink:
                    dst[x,y]=ink
                    continue
                ramp,index=gradient[c]
                u=x/(size-1)
                v=y/(size-1)
                grain=((x*73+y*43+x*y*7+no*47)%31)
                # Handheld objects are lit from above left, with a glancing reflection.
                tone=round(2.6*(u+v-.85))
                if grain<4:tone-=1
                if grain>26:tone+=1
                if source(x+1,y+1)==0:tone+=2
                if source(x-1,y-1)==0:tone-=1
                if metal and (x+y//3)%(size//2) in (0,1):tone-=2
                if metal and (x+y//3)%(size//2)==3:tone+=2
                if c==160:tone=min(1,tone)
                dst[x,y]=ramp[max(0,min(len(ramp)-1,index+tone))]
        icons[no]=out
    for no,x,y in stars:
        d=ImageDraw.Draw(icons[no])
        d.line((x-2,y,x+2,y),fill=161)
        d.line((x,y-2,x,y+2),fill=161)
        d.point((x,y),fill=160)
    return icons


def header():
    data=[]
    for size in (20,32):
        sprites=catalogue(size)
        assert len(sprites)==len({im.tobytes() for im in sprites})==24
        data.append(f'static const unsigned char trade_pixels_{size}[GOODS][{size*size}]={{\n'+',\n'.join(
            '{'+','.join(map(str,im.tobytes()))+'}' for im in sprites)+'};\n')
    return ''.join(data)
if __name__=='__main__':
    from PIL import ImageFont
    root=Path(__file__).resolve().parent
    palette=(root/'extracted/Data.pak/steel.pal').read_bytes()[:768]
    names='비단 향신료 차잎 도자기 염료 모피 유리공예 회중시계 포도주 천일염 커피콩 올리브유 양모 진주 은괴 화약 황동나침반 약초 향수 사탕수수 흑단 설원수정 청강석 공국훈장'.split()
    sheet=Image.new('RGB',(880,420),'#0a1e25')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',16)
    for i,im in enumerate(catalogue(32)):
        x=110*(i%8);y=140*(i//8)
        tile=Image.frombytes('P',im.size,bytes(c or 93 for c in im.tobytes()))
        tile.putpalette(palette)
        sheet.paste(tile.resize((96,96),Image.Resampling.NEAREST),(x+7,y+4))
        draw.text((x+55,y+110),names[i],font=font,anchor='mm',fill='#ffdc94')
    sheet.save(root.parent/'checks'/'038-goods.png')
    print('PASS',len(header()),'24 unique trade icons')
