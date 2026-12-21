"""Exercise the embedded 8-bit field renderer, minimap and hit targets."""
from test_expedition_native import *

u=ready()
s=state(u)
panel=0x13b0000;camera=panel+0x400;surface=panel+0x800;event=panel+0xc00
pixels=0x12c0000
bg=bytes([196])*(640*480)
for addr,value in [(panel,0x461954),(panel+12,640),(panel+16,480),(panel+0x38,camera),
                   (panel+0x14,surface),(surface+0x6c,640),(surface+0x50,pixels),
                   (surface+0x5c,639),(surface+0x60,479),(event+0x14,2),(HOURS,120*24)]:
    w(u,addr,value)
locks=[]
dots=[]
def boundary(v,pc,size,data):
    if pc in (0x403a70,0x403a90):
        locks.append(pc)
        ret(v)
    if pc==0x403f90:
        sp=v.reg_read(UC_X86_REG_ESP)
        dots.append((r(v,sp+4),r(v,sp+8),r(v,sp+20)))
        ret(v,24)
for pc in (0x403a70,0x403a90,0x403f90):
    u.hook_add(UC_HOOK_CODE,boundary,begin=pc,end=pc)
def paint():
    locks.clear()
    u.mem_write(pixels,bg)
    invoke(u,"we_objectives_draw",panel)
    assert locks in ([],[0x403a70,0x403a90]),locks
    return bytes(u.mem_read(pixels,len(bg)))
def click(x,y):
    w(u,event,x);w(u,event+4,y)
    return invoke(u,"we_party_pick",panel,event)

locations=(25,27,27,41,41,20,40,52)
for city in set(locations):
    w(u,ap(city)+0x34,8);w(u,ap(city)+0x38,5)
skins=set()
for i in range(8):
    w(u,s+460,255^(1<<i))
    frame=paint()
    left=244+(34 if i%2 else -34);top=196
    tile=b''.join(frame[y*640+left:y*640+left+56] for y in range(top,top+40))
    drawn=len(bg)-frame.count(196)
    assert drawn==2240-tile.count(196) and drawn>=690 and len(set(tile))>14,(i,drawn)
    assert not click(272,176)
    skins.add(tile)
    w(u,s+428+4*i,121)
    assert paint()==bg and not click(left+28,top+20)
    w(u,s+428+4*i,120)
    assert paint()!=bg
assert len(skins)==8
w(u,s+460,255)
assert paint()==bg
print("PASS eight distinct field units, contract removal and exact return date")

w(u,s+340,1);w(u,s+344,25);w(u,s+388,63)
ordinary=paint()
assert ordinary!=bg and all(ordinary[y*640:(y+1)*640]==bg[:640] for y in range(116))
w(u,s+388,0)
print("PASS experimental raid retains a normal-sized field marker")

for offset,value in [(340,3),(344,25),(348,85),(420,180),(604,4),(608,27),(612,60),(616,171)]:
    w(u,s+offset,value)
w(u,ap(27)+0x34,12)
frame=paint()
assert all(sum(frame[y*640+cx-28:y*640+cx+28].count(196) for y in range(116,156))<1550 for cx in (272,400))
for cx in (272,400):
    upper=[(x,y) for y in range(84,116) for x in range(cx-48,cx+48) if frame[y*640+x]!=196]
    assert len(upper)>400 and min(y for x,y in upper)<90
    assert not click(cx-48,84)
assert not click(262,168)  # city remains selectable
assert click(*upper[0])  # top of the enlarged reserve sprite
assert click(400,136)
assert any(t[0]=='붉은 거신' for t in u.data['texts'])
assert r(u,s+340)==3 and r(u,s+604)==4 and not r(u,G+82*4)&0x80000000
w(u,camera+8,96)
assert not click(400,136) and click(304,136)
w(u,HOURS,171*24)
frame_after=paint()
assert all(frame_after[y*640+256:y*640+352].count(196)==96 for y in range(84,156)) and not click(304,136)
w(u,0x4880e0,1)
assert paint()==bg and not click(176,136)
w(u,0x4880e0,0)
w(u,HOURS,180*24)
assert paint()==bg
print("PASS two raid targets, cancelled reserve selection, scrolling, expiry, modal guard")

w(u,HOURS,120*24);w(u,s+460,254)
w(u,camera,0x460a6c);w(u,camera+8,0);w(u,camera+0x28,WORLD)
w(u,camera+0x3c,12);w(u,camera+0x40,16)
invoke(u,'we_route_map',panel)
assert dots[1::2]==[(12,20,127),(15,14,215),(17,14,215)],dots
print("PASS minimap half tile projection and enemy colours")

# A real army at exactly the same position retains its own click target.
w(u,HOURS,147*24);w(u,ap(26)+0x34,14);w(u,ap(26)+0x38,5)
ac=0x1381000
for addr,value in [(WORLD+0xac,ac),(ac+0x808,army(1)),(ac+0x34,11),(ac+0x38,5)]:
    w(u,addr,value)
frame=paint()
assert not click(368,176)
assert all(frame[y*640+340:y*640+396]==bytes([196])*56 for y in range(156,196))
assert sum(frame[y*640+340:y*640+396].count(196) for y in range(116,156))<1550
w(u,camera+8,360);w(u,camera+12,128)
partial=paint()
assert partial!=bg
assert all(partial[y*640:y*640+36]==frame[(y+128)*640+360:(y+128)*640+396] for y in range(28))
w(u,surface+0x54,10);w(u,surface+0x58,7);w(u,surface+0x5c,24);w(u,surface+0x60,20)
clipped=paint()
assert clipped!=bg
assert all(c==(partial[j] if 10<=j%640<=24 and 7<=j//640<=20 else 196) for j,c in enumerate(clipped))
print("PASS no overlap with native army, transparent camera clipping, lock and surface bounds")

# Only the captains pulse. The glow is transparent for mouse selection,
# and lighting uses the display timer, with no advances to campaign RNG.
from field_sprites import sprites, COMPANY_MODELS
art,reference=sprites()
for addr,value in [(WORLD+0xac,0),(HOURS,120*24),(camera+8,0),(camera+12,0),
                   (surface+0x54,0),(surface+0x58,0),(surface+0x5c,639),(surface+0x60,479)]:
    w(u,addr,value)
for city in set(locations+(26,)):
    w(u,ap(city)+0x34,8);w(u,ap(city)+0x38,5)
seed=r(u,s+8)
def render_tile(i,tick):
    w(u,s+460,255^(1<<i))
    u.simple_queue['ticks']=tick
    frame=paint()
    left=244+(34 if i%2 else -34)
    return b''.join(frame[y*640+left:y*640+left+56] for y in range(196,236))
for i,m in enumerate(COMPANY_MODELS):
    frames=[render_tile(i,n*90) for n in (0,4,9,15,21,26,32)]
    assert frames[0]==frames[-1] and len(set(frames))==6
    raw=art[m].tobytes()
    assert sum(a==b and a!=0 for a,b in zip(raw,frames[1]))>sum(a!=0 for a in raw)*.95
    assert all(sum(p in (209,210,211) for p in f)>20 for f in frames)
    if i==0:
        j=next(k for k,(a,b) in enumerate(zip(raw,frames[-1])) if not a and b in (209,210,211,241,243,245) and k%56>42)
        assert not click(210+j%56,196+j//56)
w(u,s+460,255);w(u,s+340,3);w(u,s+420,180)
u.simple_queue['ticks']=0;static=paint()
u.simple_queue['ticks']=360
assert static==paint() and static!=bg and r(u,s+8)==seed
print("PASS 8 independent golden halos, glint timing, non-clickable light, static raid, RNG unchanged")
