"""Compile a compact road network shared by patrols, supply trains and marches."""
import struct
from functools import lru_cache
from heapq import heappop, heappush
from math import hypot
from archive import SRC, ROOT, entries, decode

PATROLS = ((25,26),(26,27),(27,25),(20,41),(41,52),(52,20),(40,41),(27,52))
HOMES = (63,65,66,67,69,71)
CITIES = tuple(range(1,63)) + HOMES
FERRY = {37251:39902,39902:37251}
DELTAS = (1,-1,240,-240,241,-241,239,-239,2651,-2651)

def pixels(p,q):
    return round(32*hypot(p%240-q%240,p//240-q//240))

def map_data():
    pak=(SRC/'Map.pak').read_bytes()
    _,flag,off,size,raw=next(e for e in entries(pak) if e[0]=='아시레마.map')
    b=pak[off:off+size]
    if flag:b=decode(b)
    assert len(b)==raw and struct.unpack_from('<4I',b,4)==(240,270,32,32)
    mask=b[129664:194464]
    assert set(mask)=={0,1}
    graph={}
    for p,blocked in enumerate(mask):
        if blocked:continue
        adj=[]
        for d in DELTAS[:8]:
            q=p+d
            if not 0<=q<len(mask) or mask[q] or abs(q%240-p%240)>1:continue
            if abs(d) in (239,241):
                # Do not cut across a blocked corner even on a diagonal.
                if mask[p//240*240+q%240] or mask[q//240*240+p%240]:continue
                adj.append((q,45))
            else:adj.append((q,32))
        if p in FERRY:adj.append((FERRY[p],pixels(p,FERRY[p])))
        graph[p]=adj
    land={5460}
    todo=list(land)
    for p in todo:
        for q,_ in graph[p]:
            if q not in land:
                land.add(q)
                todo.append(q)
    assert len(land)>19300 and set(FERRY)<=land
    towns=(ROOT/'extracted/Data.pak/town.dat').read_bytes()
    pts={}
    for i in CITIES:
        k=4+516*(i-1)
        name=towns[k:k+32].split(b'\0')[0]
        ix=b.rfind(name+b'\0')
        assert ix>3070000,(i,name,ix,raw)
        # The name is at the END of an 80-byte map object. +56 reads the
        # next object and silently forces every moving party off the road.
        x,y=(v//32 for v in struct.unpack_from('<II',b,ix-24))
        p=y*240+x
        door=min((v for v in land if abs(v%240-x)<=8 and abs(v//240-y)<=8),
                 key=lambda v:((v%240-x)**2+(v//240-y)**2,v))
        assert pixels(p,door)<=256
        pts[i]=(p,door)
    assert len({p[1] for p in pts.values()})==len(CITIES)
    return graph,pts

def shortest(graph,source,stop=None):
    dist={source:0}
    prev={source:None}
    todo=[(0,source)]
    while todo:
        d,u=heappop(todo)
        if d!=dist[u]:continue
        if stop==u:break
        for v,cost in graph[u]:
            alt=d+cost
            if alt<dist.get(v,10**9):
                prev[v]=u
                dist[v]=alt
                heappush(todo,(alt,v))
            elif alt==dist[v] and prev.get(u)==u-(v-u):
                # Prefer longer straight runs over zig-zagging on level ground.
                prev[v]=u
    return dist,prev

@lru_cache(maxsize=1)
def network():
    graph,pts=map_data()
    links={i:[] for i in CITIES}
    paths={}
    candidates=[]
    for k,i in enumerate(CITIES[:-1]):
        dist,prev=shortest(graph,pts[i][1])
        for j in CITIES[k+1:]:
            v=pts[j][1]
            seq=[v]
            while prev[v] is not None:
                v=prev[v]
                seq.append(v)
            candidates.append((dist[seq[0]],i,j,seq[::-1]))
    # Use a common road when it is at most 20% longer than a private path.
    for d,i,j,seq in sorted(candidates):
        known=shortest(links,i,j)[0].get(j,10**9)
        if known*100<=d*120:continue
        links[i].append((j,d))
        links[j].append((i,d))
        paths[i,j]=seq
    # If two roads double back at a city gate, add the direct bypass.
    direct={(i,j):(d,seq) for d,i,j,seq in candidates}
    while True:
        nxt={}
        bypass=set()
        for j in range(1,63):
            _,prev=shortest(links,j)
            for i in CITIES:
                if i==j:continue
                k=nxt[i,j]=prev[i]
                if k==j:continue
                n=prev[k]
                p=paths[i,k][-2] if i<k else paths[k,i][1]
                q=paths[k,n][1] if k<n else paths[n,k][-2]
                if p==q:bypass.add((min(i,n),max(i,n)))
        if not bypass:break
        for i,j in sorted(bypass):
            assert (i,j) not in paths
            d,seq=direct[i,j]
            links[i].append((j,d))
            links[j].append((i,d))
            paths[i,j]=seq
    return pts,paths,nxt

def path_between(i,j):
    pts,paths,nxt=network()
    result=[pts[i][1]]
    while i!=j:
        k=nxt[i,j]
        edge=paths[i,k] if i<k else paths[k,i][::-1]
        assert result[-1]==edge[0]
        result.extend(edge[1:])
        i=k
    return result

def routes():
    pts,_,_=network()
    pairs=list(PATROLS)+[(i,j) for i in HOMES for j in range(2,63)]
    for i,j in pairs:
        yield i,j,pts[i][0],pts[j][0],path_between(i,j)

def runs(seq):
    packs=[]
    for p,q in zip(seq,seq[1:]):
        op=DELTAS.index(q-p)
        if packs and packs[-1]%16==op and packs[-1]<240:packs[-1]+=16
        else:packs.append(op)
    return packs

def patrol_points(start,end,path):
    # Preserve the patrol's scheduled midpoint while allowing time for the
    # ferry and both approaches. Storing only turns makes sampling inexpensive.
    mid=len(path)//2
    yield start,0
    for half,leg in enumerate(([start]+path[:mid+1],path[mid:]+[end])):
        distances=[0]
        for a,b in zip(leg,leg[1:]):
            distances.append(distances[-1]+pixels(a,b))
        for k in range(1,len(leg)):
            if leg[k]==leg[k-1]:continue
            if k+1<len(leg) and leg[k+1]-leg[k]==leg[k]-leg[k-1]:continue
            yield leg[k],round((half+distances[k]/distances[-1])*72*256)

def header():
    pts,paths,nxt=network()
    assert len(paths)<=255
    towns=[(0,0,0)]*72
    for i,(p,q) in pts.items():towns[i]=p,q,pixels(p,q)
    table=[(0,0,0,0,0)]
    index={}
    code=[]
    for (i,j),seq in paths.items():
        index[i,j]=index[j,i]=len(table)
        table.append((i,j,len(code),len(seq)-1,sum(pixels(a,b) for a,b in zip(seq,seq[1:]))))
        code.extend(runs(seq))
    table.append((0,0,len(code),0,0))
    assert len(code)<65536
    via=[index[i,nxt[i,j]] if (i,j) in nxt else 0 for i in range(72) for j in range(1,63)]
    starts=[]
    points=[]
    for i,j in PATROLS:
        starts.append(len(points))
        points.extend(patrol_points(pts[i][0],pts[j][0],path_between(i,j)))
    def array(name,values,kind='unsigned char'):
        if isinstance(values[0],tuple):
            name+='[]['+str(len(values[0]))+']'
            values=['{'+','.join(map(str,row))+'}' for row in values]
            kind='unsigned short'
        else:name+='[]'
        return 'static const '+kind+' '+name+'={'+','.join(map(str,values))+'};\n'
    return (array('road_towns',towns)+array('road_links',table)+array('road_next',via)
            +array('road_steps',code)+array('road_delta',DELTAS,'short')
            +array('road_cost',[32]*4+[45]*4+[pixels(37251,39902)]*2,'unsigned short')
            +array('patrol_starts',starts,'unsigned short')+array('patrol_points',points))

if __name__=='__main__':print(len(header()))

