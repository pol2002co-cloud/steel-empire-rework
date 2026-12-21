"""Check live fleet drawing through the native world and radar paint hooks."""
from struct import pack

from sea_routes import PORTS, XY, berths, routes, visible, water
from test_field_units import (u, s, w, r, camera, panel, surface, paint, dots,
                              bg, HOURS, invoke, click)


START = 2400
FLEET = s + 7256
BUILD, DOCK, SAIL, PIRATE, STORM = range(1,6)
SEA = water()
BUOYS = [x+240*y for x,y in XY]
PIERS = list(berths())
for buoy, (a,b) in zip(BUOYS, PIERS):
    assert len({buoy,a,b}) == 3
    assert visible(SEA, buoy, a) and visible(SEA, buoy, b)
    assert max(abs(a%240-b%240), abs(a//240-b//240)) >= 2

# Bare map: reuse the field fixture with no companies or raids on the map.
for address, value in ((s+460,255), (s+340,0), (s+604,0),
                       (HOURS-4,256), (HOURS+4,0), (HOURS,START)):
    w(u,address,value)
u.simple_queue['ticks'] = 0
seed = r(u,s+8)


def vessel(slot, mode, start=1, end=27, hours=73, event=0):
    underway = mode>=SAIL
    header = (slot+1,start,end if underway else 0,
              START if mode!=DOCK else 0,START+hours if mode!=DOCK else 0,
              mode,100,0,event,0)
    u.mem_write(FLEET+slot*136, pack('<10I',*header)+bytes(96))


def center(tile):
    return 32*(tile%240)+16,32*(tile//240)+16


def focus(x,y):
    w(u,camera+8,x-320)
    w(u,camera+12,y-210)


def badge(frame, slot, x, y, color):
    # Top stripe is outside the animated sprite, at a stable screen offset.
    start = (y-26)*640+x-3+(slot-1)*11
    assert frame[start:start+7] == bytes([color])*7,(slot,x,y,color)


def pixel(lane, t):
    for (p,a),(q,b) in zip(lane,lane[1:]):
        if b>=t:
            return tuple(16+32*(c*(b-t)+d*(t-a))//(b-a)
                         for c,d in ((p%240,q%240),(p//240,q//240)))
    raise AssertionError(t)


def check():
    focus(*center(BUOYS[0]))
    vessel(0,BUILD,hours=24)
    assert paint()==bg
    for slot in range(3):
        vessel(slot,DOCK)
    frame=paint()
    for slot,tile in enumerate((BUOYS[0],*PIERS[0])):
        wx,wy=center(tile)
        x,y=wx-r(u,camera+8),wy-r(u,camera+12)
        badge(frame,slot,x,y,209)
        assert sum(v!=196 for k in range(y-16,y+16)
                   for v in frame[k*640+x-28:k*640+x+28])>130
        assert not click(x,y)
    assert r(u,s+8)==seed
    # A ship leaving its assigned berth starts where it was moored.
    for slot in range(3):
        vessel(slot,SAIL)
    frame=paint()
    for slot,tile in enumerate((BUOYS[0],*PIERS[0])):
        x,y=center(tile)
        badge(frame,slot,x-r(u,camera+8),y-r(u,camera+12),32)
    print('PASS 15 ports, distinct berths for all 3 ships, no construction sprites or click stealing')

    u.mem_write(FLEET+136,bytes(2*136))
    lane=routes()[PORTS.index(27)-1]
    length=lane[-1][1]
    for start,end in ((1,27),(27,1)):
        vessel(0,SAIL,start,end,72)
        for hour,sub in ((0,0),(0,64),(0,128),(1,0),(24,0),(36,0),(48,0),(70,0),(72,0)):
            w(u,HOURS,START+hour)
            w(u,HOURS+4,sub)
            base=length//2 if hour>=36 else 0
            span=length-base if base else length//2
            t=base+((hour-(36 if base else 0))*span+(sub*span+128)//256+18)//36
            x,y=pixel(lane,t if start==1 else length-t)
            assert y//32*240+x//32 in SEA
            focus(x,y)
            badge(paint(),0,320,210,32 if hour<72 else 209)
    print('PASS both directions over ocean, 1/256 hour motion, midpoint and arrival')

    # A delayed journey or an unresolved encounter never backtracks.
    x,y=pixel(lane,length//2)
    focus(x,y)
    for mode,event in ((STORM,2),(PIRATE,80)):
        vessel(0,mode,event=event)
        w(u,HOURS,START+56)
        badge(paint(),0,320,210,68)
    vessel(0,SAIL,event=24,hours=97)
    for hour in (36,37,59,60):
        w(u,HOURS,START+hour)
        badge(paint(),0,320,210,209 if hour<60 else 32)
    reference=paint()
    u.simple_queue['ticks']=315
    animated=paint()
    assert animated!=reference and r(u,s+8)==seed
    badge(animated,0,320,210,32)
    print('PASS odd-hour pause, pirate/storm flags and 24h shelter hold, timed animation without RNG')

    # Native minimap coordinates at the same world-pixel position.
    w(u,camera+8,0)
    w(u,camera+0x3c,(42-x//64)&0xffffffff)
    w(u,camera+0x40,(34-y//64)&0xffffffff)
    dots.clear()
    invoke(u,'we_route_map',panel)
    assert dots[-2:]==[(40,32,0),(41,33,32)],dots
    focus(x,y)
    # A translated camera and a partial dirty rectangle must agree with
    # the same pixels of the full image, including clipped bow and wake.
    w(u,camera+8,x-4)
    w(u,camera+12,y-7)
    cut=paint()
    assert cut!=bg
    assert all(cut[j*640:j*640+60]==animated[(j+203)*640+316:(j+203)*640+376]
               for j in range(45))
    for off,v in ((0x54,2),(0x58,4),(0x5c,14),(0x60,15)):
        w(u,surface+off,v)
    small=paint()
    assert small!=bg
    assert all(c==(cut[j] if 2<=j%640<=14 and 4<=j//640<=15 else 196)
               for j,c in enumerate(small))
    w(u,0x4880e0,1)
    assert paint()==bg
    print('PASS radar projection, viewport scroll, repaint clipping and modal guard')


if __name__=='__main__':
    check()
