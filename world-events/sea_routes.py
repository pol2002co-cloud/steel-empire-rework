"""Sailing lanes on the same 240 x 270 Asirema tiles used by imperial_map."""
from functools import lru_cache
import struct

from archive import SRC, decode, entries
from terrain import pixels, shortest

# Port order is persistent. Forum uses an outer harbour east of the city.
PORTS = (1, 6, 8, 14, 17, 21, 25, 26, 27, 32, 35, 39, 47, 55, 59)
XY = ((200, 48), (195, 33), (119, 50), (90, 89), (208, 55),
      (172, 135), (52, 158), (71, 151), (35, 150), (35, 201),
      (152, 152), (219, 165), (70, 250), (123, 255), (223, 233))


@lru_cache(maxsize=1)
def water():
    pak = (SRC / 'Map.pak').read_bytes()
    _, flag, offset, size, raw = next(e for e in entries(pak) if e[0] == '아시레마.map')
    data = pak[offset:offset+size]
    if flag:
        data = decode(data)
    assert len(data) == raw and struct.unpack_from('<4I', data, 4) == (240, 270, 32, 32)
    return {p for p, tile in enumerate(struct.unpack_from('<64800H', data, 64)) if tile >= 2018}


def visible(sea, p, q):
    """Walk tile boundaries in crossing order. A corner needs both sides clear."""
    dx, dy = q % 240 - p % 240, q // 240 - p // 240
    sx, sy = (1 if dx > 0 else -1), (240 if dy > 0 else -240)
    dx, dy = abs(dx), abs(dy)
    error = dy - dx
    while p != q:
        if not error and (p+sx not in sea or p+sy not in sea):
            return False
        if error <= 0:
            p += sx
        if error >= 0:
            p += sy
        if p not in sea:
            return False
        error += (2*dy if error <= 0 else 0) - (2*dx if error >= 0 else 0)
    return True


@lru_cache(maxsize=1)
def routes():
    sea = water()
    graph = {}
    for p in sea:
        near = [p+d for d in (1, -1, 240, -240) if p+d in sea and abs(p % 240 - (p+d) % 240) <= 1]
        # Prefer open water over hugging the shoreline on otherwise similar paths.
        edge = 8 if len(near) < 4 else 0
        graph[p] = [(q, 32+edge) for q in near]
        for x, y in ((-1, -240), (-1, 240), (1, -240), (1, 240)):
            if p+x in near and p+y in near and p+x+y in sea:
                graph[p].append((p+x+y, 45+edge))
    docks = [240*y+x for x, y in XY]
    lanes = []
    for i, start in enumerate(docks[:-1]):
        _, prev = shortest(graph, start)
        for dest in docks[i+1:]:
            path = [dest]
            while path[-1] != start:
                path.append(prev[path[-1]])
            # Only retain a turn where the next straight line would cross land.
            lane = [(start, 0)]
            k = len(path) - 1
            while k:
                p = path[k]
                k = next(j for j in range(k) if visible(sea, p, path[j]))
                lane.append((path[k], lane[-1][1] + pixels(p, path[k])))
            lanes.append(lane)
    return lanes


def berths():
    """Secondary moorings. Each has a clear approach to the port's main buoy."""
    sea = water()
    for x,y in XY:
        p = 240*y+x
        options = []
        for dy in range(-3,4):
            for dx in range(-3,4):
                q = p + 240*dy + dx
                if max(abs(dx),abs(dy)) < 2 or q not in sea or not visible(sea,p,q):
                    continue
                clear = sum(q+d in sea for d in (-1,1,-240,240))
                options.append((pixels(p,q),-clear,q))
        options.sort()
        a = options[0][2]
        b = next(q for _,_,q in options if max(abs(q%240-a%240),abs(q//240-a//240)) >= 2)
        yield a,b


def header():
    lanes = routes()
    offsets = [0]
    for lane in lanes:
        offsets.append(offsets[-1]+len(lane))
    assert max(offsets) < 65536 and all(lane[-1][1] < 65536 for lane in lanes)
    def pairs(values):
        return ','.join('{%d,%d}' % v for v in values)
    return ('#define SEA_PORTS %d\n' % len(PORTS)
            + 'static const unsigned char ports[SEA_PORTS]={' + ','.join(map(str, PORTS)) + '};\n'
            + 'static const unsigned char sea_xy[SEA_PORTS][2]={' + pairs(XY) + '};\n'
            + 'static const unsigned short sea_berth[SEA_PORTS][2]={' + pairs(berths()) + '};\n'
            + 'static const unsigned short sea_offsets[]={' + ','.join(map(str, offsets)) + '};\n'
            + 'static const unsigned short sea_nodes[][2]={\n' + ',\n'.join(map(pairs, lanes)) + '\n};\n'
            + r"""
/* An undirected lane is stored once. Its stations hold tile and cumulative pixels. */
static int sea_lane(int i,int j){
    if((unsigned)i>=SEA_PORTS||(unsigned)j>=SEA_PORTS||i==j)return -1;
    if(i>j){int k=i;i=j;j=k;}
    return i*(2*SEA_PORTS-i-1)/2+j-i-1;
}
static int sea_distance(int i,int j){
    int k=sea_lane(i,j);
    return k<0?0:(sea_nodes[sea_offsets[k+1]-1][1]+16)/32;
}
static void sea_point(int i,int j,int pct,int *x,int *y){
    int k=sea_lane(i,j);
    if(k<0){
        *x=(unsigned)i<SEA_PORTS?sea_xy[i][0]:0;
        *y=(unsigned)i<SEA_PORTS?sea_xy[i][1]:0;
        return;
    }
    if(pct<0)pct=0;
    if(pct>1000)pct=1000;
    int a=sea_offsets[k],last=sea_offsets[k+1]-1;
    int place=(sea_nodes[last][1]*(i>j?1000-pct:pct)+500)/1000;
    while(a+1<last&&sea_nodes[a+1][1]<place)a++;
    int p=sea_nodes[a][0],q=sea_nodes[a+1][0],length=sea_nodes[a+1][1]-sea_nodes[a][1];
    int t=place-sea_nodes[a][1];
    *x=((p%240)*(length-t)+(q%240)*t+length/2)/length;
    *y=((p/240)*(length-t)+(q/240)*t+length/2)/length;
}
""")
