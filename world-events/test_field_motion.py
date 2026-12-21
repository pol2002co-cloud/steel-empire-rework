"""Exercise moving and stationary native field poses in the linked engine."""
from test_field_units import *
from interface_skin import PAL
from PIL import Image

# Visible caravan / performance frames, each with an identical camera.
w(u,s+460,255)
w(u,s+340,0)
for city,x in ((1,2),(2,10)):
    w(u,ap(city)+0x34,x)
    w(u,ap(city)+0x38,3)
w(u,HOURS,120*24)
w(u,s+620+24,2)
w(u,s+1000+24,1)
w(u,s+652+24,125)
def cycle(delay):
    tiles=[]
    for i in range(5):
        u.simple_queue['ticks']=1+i*delay
        frame=paint()
        indexes=[j for j,color in enumerate(frame) if color!=196]
        assert indexes
        xs=[x%640 for x in indexes]
        ys=[x//640 for x in indexes]
        assert max(xs)-min(xs)<56 and max(ys)-min(ys)<40
        assert max(xs)<400 and min(xs)>20
        tiles.append(frame)
    assert tiles[0]==tiles[4] and len(set(tiles))>=3
    return tiles[:4]
journey=cycle(120)
w(u,s+620+24,1)
w(u,s+1000+24,2)
w(u,s+652+24,130)
show=cycle(165)
assert not set(show).intersection(journey)
w(u,s+620+24,0)
w(u,s+460,254)
w(u,HOURS,147*24)
w(u,ap(26)+0x34,14)
def box(frames):
    samples=[]
    for frame in frames:
        im=Image.frombytes("P",(640,480),frame)
        im.putpalette(PAL)
        area=im.point([255 if i!=196 else 0 for i in range(256)],'L').getbbox()
        assert area
        left,top,right,bottom=area
        samples.append((im,area))
    x,y=samples[0][1][:2]
    return [im.crop((x-4,y-3,x+60,y+41)) for im,area in samples]
tanks=[]
w(u,HOURS-4,16)
for t in range(4):
    w(u,HOURS+4,4*t)
    tanks.append(paint())
# Animation must extend into the tracks, not just light on top.
trucks=box(tanks)
assert len(set(im.crop((7,26,48,35)).tobytes() for im in trucks))>1
w(u,HOURS+4,0)
assert paint()==tanks[0]
assert r(u,s+8)==seed
films=[]
for frameset in zip(trucks,box(journey),box(show)):
    sheet=Image.new('RGB',(64*3,44))
    for i,im in enumerate(frameset):sheet.paste(im,(i*64,0))
    films.append(sheet.resize((768,176),Image.Resampling.NEAREST))
films[0].save(ROOT.parent/'checks/field-motion.gif',save_all=True,append_images=films[1:],duration=150,loop=0)
print("PASS moving track, travelling and stage steps, no extra field pixels or RNG changes")

# Face the actual segment. A diagonal on an alternate map must not inherit
# the southeast pose simply because the destination is farther east.
from field_sprites import stock, field
views=stock('World.pak',[f'mcha{face}wlk' for face in range(5)],True)
for face,(dx,dy) in enumerate(((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))):
    for city,sign in ((25,-3),(26,3)):
        w(u,ap(city)+0x34,9+sign*dx)
        w(u,ap(city)+0x38,7+sign*dy)
    expected=field(views[f'mcha{min(face,8-face)}wlk'][0])
    if face>4:expected=expected.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    image=Image.frombytes('L',(640,480),paint()).crop((276,220,332,260))
    raw=expected.tobytes()
    assert sum(a==b and a!=0 for a,b in zip(raw,image.tobytes()))>sum(a!=0 for a in raw)*.94,face
    assert click(304,240)
print('PASS eight headings, matching moving targets and clock rewind')

# Follow the longest ferry crossing over successive fractions of an hour.
# The top of the pennant gives an exact anchor independent of the hull pose.
from terrain import routes, patrol_points
# The corrected 25 and 26 are neighbours on the island. Patrol 8 takes
# the ferry east from the island to the mainland during odd months.
w(u,s+460,127)
_,_,start,end,path=next(row for row in routes() if row[:2]==(27,52))
for city,pos in ((27,start),(52,end)):
    w(u,ap(city)+0x34,pos%240)
    w(u,ap(city)+0x38,pos//240)
points=list(patrol_points(start,end,path))
lo,hi=next((a,b) for a,b in zip(points,points[1:]) if abs(a[0]-b[0])==2651)
mid=(lo[1]+hi[1])//32
for tick in range(mid-3,mid+4):
    w(u,HOURS,174*24+tick//16)
    w(u,HOURS+4,tick%16)
    def interp(a,b):
        return 32*a+int(32*(b-a)*(tick*16-lo[1])/(hi[1]-lo[1]))
    x=interp(lo[0]%240,hi[0]%240)
    y=interp(lo[0]//240,hi[0]//240)
    w(u,camera+8,x-288)
    w(u,camera+12,y-224)
    frame=paint()
    assert frame[220*640+283]==210 and click(304,240)
    if tick!=mid-3:assert 0 < max(abs(x-last_x),abs(y-last_y)) <= 4
    last_x,last_y=x,y
assert r(u,s+8)==seed
print('PASS smooth ferry travel at 16 ticks/hour with a tracking camera')
