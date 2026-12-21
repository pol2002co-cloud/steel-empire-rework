"""Original 20px UI glyphs, drawn directly in the game's indexed palette."""
from PIL import Image, ImageDraw

def header():
    sprites = {}
    ink, edge, gold, light, shade = 95, 245, 240, 209, 249
    steel, white, teal, deep, red = 146, 208, 81, 88, 70

    def start(name):
        sprites[name] = img = Image.new('L',(20,20))
        d = ImageDraw.Draw(img)
        return d, d.line, d.rectangle, d.polygon, d.ellipse

    d,l,r,p,e = start('BOOK')
    r((1,4,18,16),shade,ink)
    for x in (2,10):
        r((x,3,x+7,14),192,edge)
        l((x+1,4,x+6,4),white)
        for y in (7,9,11): l((x+2,y,x+5,y),99)
    l((9,4,9,15),shade); p([(12,3),(14,3),(14,10),(13,8),(12,10)],red)
    d,l,r,p,e = start('ORDER')
    r((4,3,15,17),193,edge);r((5,4,13,15),192)
    for y in (2,15): r((3,y,16,y+2),gold,shade);l((4,y,15,y),light)
    for y in (6,8,10):l((6,y,12,y),98)
    p([(12,13),(17,13),(17,19),(14,17),(12,19)],70)
    e((11,10,17,16),72,shade);e((12,11,15,14),68);l((13,11,14,11),light)
    d,l,r,p,e = start('MAP')
    for x,y,b in [(1,5,192),(7,3,195),(13,5,192)]:
        a=-2 if x!=7 else 2
        p([(x,y),(x+5,y+a),(x+5,y+a+11),(x,y+11)],b,edge)
    l([(2,12),(6,10),(9,11),(13,7),(17,6)],88,2)
    l((12,9,16,13),72,2);l((16,9,12,13),72,2)
    d,l,r,p,e = start('SHIP')
    p([(1,12),(18,12),(14,16),(5,16)],edge,shade);l((1,12,18,12),light)
    l((9,1,9,13),gold);p([(8,3),(2,10),(8,10)],192);p([(10,3),(16,10),(10,10)],white)
    p([(10,1),(15,2),(10,3)],red)
    for x in (1,7,13): l([(x,17),(x+2,16),(x+5,17)],teal)
    d,l,r,p,e = start('FLAG')
    l((4,3,4,17),edge,2);l((4,3,4,17),light)
    p([(6,3),(17,5),(14,8),(17,11),(6,10)],71,shade)
    l((6,3,16,5),gold);l((6,10,16,11),edge);e((8,5,11,8),light)
    e((3,1,6,4),gold);r((2,16,7,18),edge);l((2,16,7,16),light)
    d,l,r,p,e = start('CROWN')
    p([(2,6),(6,10),(10,3),(14,10),(18,6),(16,15),(4,15)],gold,edge)
    for x,y in ((2,5),(10,3),(18,5)):e((x-1,y-1,x+1,y+1),light)
    p([(10,7),(12,10),(10,13),(8,10)],71)
    l((4,14,16,14),shade);l((4,15,16,15),light);l((4,16,16,16),edge)
    d,l,r,p,e = start('PERSON')
    e((2,12,17,23),88,teal);r((5,16,15,19),93);l((8,12,10,16,12,12),light)
    e((6,3,13,12),17,98);r((7,5,12,8),16);l((8,8,8,9),ink);l((11,8,11,9),ink)
    p([(4,6),(6,2),(12,1),(15,5),(13,6)],steel,151);l((6,3,11,2),white);l((6,6,13,6),edge)
    d,l,r,p,e = start('TOOLS')
    l((4,16,14,6),151,5);l((4,16,14,6),steel,3);l((4,15,13,6),white)
    e((9,1,18,10),steel);p([(15,0),(13,5),(15,6),(19,3),(19,0)],0)
    e((1,13,7,19),steel,149);e((3,15,5,17),ink)
    l((4,4,16,16),edge,3);l((4,3,17,16),gold)
    l((2,7,8,1),gold,4);l((1,6,7,0),light)
    d,l,r,p,e = start('BATTLE')
    for a in (1,-1):
        def xy(x,y):return (x if a==1 else 19-x,y)
        l([xy(3,16),xy(7,12)],edge,3)
        p([xy(6,12),xy(15,2),xy(18,1),xy(17,5),xy(8,14)],steel)
        l([xy(7,12),xy(17,2)],white)
        l([xy(3,10),xy(9,16)],gold,2);e((*xy(3+a*-1,16),*xy(3+a,18)),light)
    d,l,r,p,e = start('LAB')
    p([(7,3),(12,3),(12,8),(18,16),(17,18),(2,18),(1,16),(7,8)],93,white)
    l((6,3,13,3),steel,2);p([(7,11),(12,11),(16,16),(3,16)],84)
    l((7,11,13,11),32);l((4,16,15,16),teal);e((7,13,9,15),white);e((12,0,14,2),32)
    d,l,r,p,e = start('BASE')
    r((2,7,17,17),151,ink)
    for x in (2,13):
        r((x,4,x+4,16),steel,150);r((x,3,x+1,5),white);r((x+3,3,x+4,5),white)
        r((x+2,8,x+2,10),93)
    l((7,7,12,7),white);r((8,12,11,17),ink);l((9,11,10,11),ink)
    r((1,17,18,18),149);l((9,1,9,6),gold);p([(10,1),(15,2),(10,4)],red)
    d,l,r,p,e = start('GOLD')
    for x,top in [(1,8),(9,4)]:
        for y in range(14,top-1,-3):
            e((x,y,x+9,y+4),edge,shade);e((x,y-1,x+9,y+2),gold,edge);l((x+2,y,x+6,y),light)
    d,l,r,p,e = start('SAVE')
    p([(2,2),(14,2),(17,5),(17,17),(2,17)],89,teal)
    r((5,2,13,7),steel);r((10,2,11,5),ink);r((5,10,14,17),192)
    for y in (12,14):l((7,y,12,y),98)
    d,l,r,p,e = start('BACK')
    l([(7,4),(2,9),(7,14)],steel,3);l([(2,9),(14,9),(17,12),(17,16)],steel,3)
    l((4,8,14,8),white)
    d,l,r,p,e = start('OK')
    l([(2,9),(7,15),(17,4)],84,5);l([(2,8),(7,14),(17,3)],32,3)
    d,l,r,p,e = start('LOCK')
    e((5,1,14,13),None,steel,2);r((3,8,16,17),edge,shade)
    l((4,8,15,8),light);e((8,10,11,13),ink);l((10,13,10,15),ink,2)
    d,l,r,p,e = start('NEXT')
    for x in (4,10):l([(x,4),(x+5,9),(x,15)],gold,3)
    d,l,r,p,e = start('COMPASS')
    e((1,1,18,18),93,edge);e((3,3,16,16),None,88)
    p([(15,3),(12,11),(8,8)],gold);p([(4,16),(8,8),(12,11)],white);e((9,9,10,10),red)
    d,l,r,p,e = start('IRON')
    for x,y in ((1,11),(10,11),(5,5)):
        p([(x,y+5),(x+2,y),(x+7,y),(x+8,y+5)],steel,151)
        l((x+2,y,x+7,y),white);l((x+1,y+4,x+6,y+4),149)
    d,l,r,p,e = start('OIL')
    p([(10,1),(17,12),(16,15),(13,18),(7,18),(4,15),(3,12)],89,145)
    e((6,9,14,16),94);l([(6,11),(6,13),(8,15)],white)
    return ('enum {'+','.join('PIC_'+k for k in sprites)+'};\n'
            'static const unsigned char cmd_icons[][400]={\n'+
            ',\n'.join('{'+','.join(map(str,im.tobytes()))+'}' for im in sprites.values())+'};\n')
