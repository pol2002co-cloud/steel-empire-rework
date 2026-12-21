"""Check the linked field renderer at the two ends of each real patrol route."""
from itertools import islice
from test_field_units import *
from terrain import routes
from field_sprites import raid_sprites

for addr, value in ((s+340,0), (s+604,0), (HOURS-4,16)):
    w(u,addr,value)
for i, (a,b,start,end,_) in enumerate(islice(routes(),8)):
    for city,pos in ((a,start),(b,end)):
        w(u,ap(city)+0x34,pos%240)
        w(u,ap(city)+0x38,pos//240)
    w(u,s+460,255^(1<<i))
    for month in (5,6):
        town=(start,end)[(month+i)%2]
        w(u,camera+8,(town%240)*32-288)
        w(u,camera+12,(town//240)*32-224)
        x=304+(34 if i%2 else -34)
        # City position is the same on the final tick, on arrival and on departure.
        # The mirrored pennant can change sides when the vehicle turns around.
        for day,tick in ((0,-1),(0,0),(24,1)):
            w(u,HOURS,(month*30+day)*24+tick//16)
            w(u,HOURS+4,tick%16)
            frame=paint()
            assert any(frame[640*y+px+dx]==210 for dx in (-21,20)
                       for y in range(256,265) for px in range(x-4,x+5)),(i,month,day,tick)
            assert click(x,280) and not click(304,240),(i,month,day,tick)
assert r(u,s+8)==seed
print('PASS both endpoints of all eight routes, arrival, departure and month rollover')

w(u,s+460,255)
for city,col in ((25,8),(27,12)):
    w(u,ap(city)+0x34,col)
    w(u,ap(city)+0x38,5)
for addr,value in ((camera+8,0),(camera+12,0),(s+344,25),(s+608,27),
                   (s+420,300),(s+616,300)):
    w(u,addr,value)
for kind, sprite in enumerate(raid_sprites(),3):
    w(u,s+340,kind)
    w(u,s+604,kind)
    frame=paint()
    for cx,mirror in ((272,False),(400,True)):
        for row in range(72):
            j=(row+84)*640+cx-48
            expected=bytes(c or 196 for c in sprite.crop((0,row,96,row+1)).tobytes())
            assert frame[j:j+96]==(expected[::-1] if mirror else expected),(kind,mirror,row)
        upper=next((x,y) for y in range(84,116) for x in range(cx-48,cx+48) if frame[y*640+x]!=196)
        assert click(*upper) and not click(cx,176),(kind,mirror)
print('PASS pixel-exact four raid sprites and four mirrored reserves with independent hit targets')
