"""Check canonical town registration, terrain, game-clock motion and map dots."""
from terrain import CITIES, PATROLS, map_data, network, path_between, pixels

def validate_network():
    graph,expected=map_data()
    towns,links,via=network()
    # Independent anchors recorded from the stock game and a live save.
    for city,x,y in ((1,184,62),(25,52,157),(26,69,149),(40,223,183),(52,50,237)):
        assert towns[city][0]==x+240*y,(city,towns[city])
    checked=0
    for i in CITIES:
        for j in range(1,63):
            if i==j:continue
            route=path_between(i,j)
            assert route[0]==expected[i][1] and route[-1]==expected[j][1]
            assert len(set(route))==len(route),(i,j)
            assert all((q,pixels(p,q)) in graph[p] for p,q in zip(route,route[1:]))
            assert sum(pixels(p,q) for p,q in zip(route,route[1:]))<20000
            checked+=1
    assert len(via)==checked and len(links)<=255
    print('PASS',checked,'walkable legs, town anchors, no cut corners or backtracking')

def point(i,j,t,span):
    towns,_,_=network()
    path=[towns[i][0],*path_between(i,j),towns[j][0]]
    legs=[(p,q,pixels(p,q)) for p,q in zip(path,path[1:]) if p!=q]
    d=t*sum(k for p,q,k in legs)//span
    for p,q,k in legs:
        if d<=k:
            return (32*(p%240)+int(32*(q%240-p%240)*d/k),
                    32*(p//240)+int(32*(q//240-p//240)*d/k))
        d-=k
    raise AssertionError('past destination')

if __name__=='__main__':
    validate_network()
    from test_expedition_native import *
    u=ready()
    s=state(u)
    panel=0x13b0000
    mini=panel+0x400
    dots=[]
    for addr,value in [(panel,0x461954),(panel+12,640),(panel+16,480),
                       (panel+0x38,mini),(panel+0x14,panel+0x800),
                       (mini,0x460a6c),(mini+0x28,WORLD),(s+460,255),(HOURS-4,16)]:
        w(u,addr,value)
    def edge(v,pc,size,data):
        if pc==0x403f90:
            sp=v.reg_read(UC_X86_REG_ESP)
            dots.append((r(v,sp+4),r(v,sp+8),r(v,sp+20)))
            ret(v,24)
        else:ret(v)
    for pc in (0x403a70,0x403a90,0x403f90):
        u.hook_add(UC_HOOK_CODE,edge,begin=pc,end=pc)
    seed=r(u,s+8)
    for k,i,j in ((0,1,25),(1,26,40),(2,58,6),(3,40,26),(4,25,26),(5,21,42),(6,42,21),(7,1,61)):
        for city in (i,j):
            tile=network()[0][city][0]
            w(u,ap(city)+0x34,tile%240)
            w(u,ap(city)+0x38,tile//240)
        days=12 if k<3 else 9 if k<6 else 10
        dwell=int(k>=6 and i!=1)*24*16
        w(u,s+620+4*k,j)
        w(u,s+1000+4*k,i|(17<<8))
        w(u,s+652+4*k,120+days)
        span=days*24*16
        for tick in (0,1,29,342,555,span//2-1,span//2,span//2+1,span-1,span,1):
            w(u,HOURS,120*24+tick//16)
            w(u,HOURS+4,tick%16)
            x,y=point(i,j,max(0,tick-dwell),span-dwell)
            w(u,mini+0x3c,(45-x//64)&0xffffffff)
            w(u,mini+0x40,(37-y//64)&0xffffffff)
            dots.clear()
            invoke(u,'we_route_map',panel)
            assert dots[1:]==[(44,36,210 if k<3 else 160 if k<6 else 182)],(i,j,tick,x,y,dots)
        w(u,s+620+4*k,0)
    assert r(u,s+8)==seed
    print('PASS eight parties on the linked minimap including ferry, performance stop and rewind')

