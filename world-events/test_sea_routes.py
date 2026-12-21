"""Validate chart coordinates, lane tables and the native interpolation rule."""
from itertools import combinations

from sea_routes import PORTS, XY, header, routes, water
from terrain import map_data, pixels


def point(lane, pct):
    at = (lane[-1][1]*pct+500)//1000
    for (p, a), (q, b) in zip(lane, lane[1:]):
        if b >= at:
            return tuple((start*(b-at)+end*(at-a)+(b-a)//2)//(b-a)
                         for start, end in ((p % 240, q % 240), (p // 240, q // 240)))
    raise AssertionError('past arrival')


def verify():
    water_tiles = water()
    # Derive the connected sea independently of the sailing graph. Ignore lakes.
    open_sea, queue = {0}, [0]
    for p in queue:
        for step in (-1, 1, -240, 240):
            q = p+step
            if q in water_tiles and q not in open_sea and abs(p % 240-q % 240) <= 1:
                open_sea.add(q)
                queue.append(q)
    _, towns = map_data()
    assert PORTS == (1,6,8,14,17,21,25,26,27,32,35,39,47,55,59)
    assert len(set(XY)) == len(PORTS)
    for i, (x,y) in zip(PORTS, XY):
        dock = x+240*y
        assert dock in open_sea and 0 <= y <= 255
        city = towns[i][0]
        assert pixels(city,dock) == min(pixels(city,p) for p in open_sea if p//240 <= 255)
    lanes, count = routes(), len(PORTS)
    assert len(lanes) == count*(count-1)//2
    assert header().isascii()
    assert 4*sum(map(len,lanes))+2*(1+len(lanes))+3*count < 4500
    for k, (i,j) in enumerate(combinations(range(count), 2)):
        assert k == i*(2*count-i-1)//2+j-i-1
        lane = lanes[k]
        assert point(lane,0) == XY[i] and point(lane,1000) == XY[j]
        assert 0 == lane[0][1] < lane[-1][1] < 65536
        for (p,a),(q,b) in zip(lane,lane[1:]):
            assert b-a == pixels(p,q) > 0
            # Sample at subpixel increments and check diagonal corners.
            n = b-a
            old = p
            for t in range(1,n+1):
                x = ((p%240)*(n-t)+(q%240)*t+n//2)//n
                y = ((p//240)*(n-t)+(q//240)*t+n//2)//n
                cur = y*240+x
                assert cur in open_sea
                if x != old%240 and y != old//240:
                    assert y*240+old%240 in open_sea and old//240*240+x in open_sea
                old = cur
        for pct in range(1001):
            x,y = point(lane,pct)
            assert x+240*y in open_sea
    assert (lanes[7][-1][1]+16)//32 == 243  # Forum to Eposos follows the north coast.
    print('PASS 15 anchored ports, 105 paired lanes, 1001 positions per lane, water-only crossings')


if __name__ == '__main__':
    verify()
