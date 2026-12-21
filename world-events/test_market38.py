"""Check both sprite sizes and the entire 24-column appendix through game I/O."""
from test_expedition_save import load, ready_save, save, state, w, HOURS, r, SAVE_BYTES
from trade_icons import catalogue
from pathlib import Path
import struct

for side in (20,32):
    images=catalogue(side)
    assert len(images)==len({im.tobytes() for im in images})==24
    for sprite in images:
        assert sprite.size==(side,side)
        ix=set(sprite.tobytes())
        assert {0,1} <= ix and len(ix)>=9 and 124 not in ix
        assert not ix.intersection(range(224,240))
print('PASS 48 distinct sprites, two sizes, transparent surround, ink and indexed colours')
u=ready_save()
s=state(u)
month=r(u,HOURS)//720+1
entry=s+4720+(month-1)%2*292
w(u,entry,month)
w(u,s+4620,r(u,HOURS)//168)
for g in range(24):
    army=g%9
    base=s+3456+army*100
    w(u,base,army+15)
    u.mem_write(base+4+g*4,struct.pack('<HBB',200+g,1,g+1))
    for c in range(11):
        u.mem_write(s+4356+24*c+g,struct.pack('b',(g+c)%11-5))
    for k,n in enumerate((1,270+g,240+g)):
        w(u,entry+4+96*k+4*g,n)
    if army==8:
        u.mem_write(s+7072+army*20,struct.pack('<5I',army+15,27,1,r(u,HOURS)+3,2))
before=bytes(u.mem_read(s+3456,SAVE_BYTES-3456))
assert save(u,0)
u.mem_write(s+3456,bytes(len(before)))
load(u,0)
assert bytes(u.mem_read(state(u)+3456,len(before)))==before
print('PASS all 24 cargo columns, 11 pressure rows, two dozen sales and a pending pirate encounter survive save/reload')
