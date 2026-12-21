"""Run the stock HQ decision and the world tick with saturated enemy rosters.

Travel time is shortened by handing ordered actors to the stock arrival
handler. No script, battle, or garrison is resolved by the monthly planner.
"""
from test_expedition_native import (G, HOURS, PARENT, WORLD, ap, tp, state, r, w,
    ready, invoke, no_armies, ret, UC_HOOK_CODE, UC_X86_REG_ECX, UC_X86_REG_ESP)
from pathlib import Path
from struct import unpack_from

BASES=(63,65,66,67,69,71)
MANAGER=0x4100000
HEAD=MANAGER+0x400
DATA=Path('extracted/Data.pak/town.dat').read_bytes()

def actor(k):
    return 0x4110000+k*0x1000

def patrol(k):
    return tp(BASES[k//2])+0x104+(k%2)*0x55b0

def setup():
    u=ready()
    no_armies(u)
    s=state(u)
    w(u,G+94*4,0x43504e31)
    w(u,0x48d394,MANAGER)
    w(u,MANAGER+4,HEAD)
    w(u,HEAD,HEAD)
    w(u,HEAD+4,HEAD)
    for i in (*range(1,63),*BASES):
        country,_,flags=unpack_from('<3I',DATA,4+(i-1)*516+32)
        w(u,tp(i),WORLD)
        w(u,tp(i)+8,country)
        w(u,tp(i)+16,flags)
        w(u,ap(i)+8,1)
    for i,base in enumerate(BASES):
        home=tp(base)
        w(u,home+0xa0,0x1201000)
        for slot in range(9):
            a=home+0x104+slot*0x55b0
            w(u,a,base-51)
            w(u,a+4,home)
            w(u,a+0x14,slot+1)
            w(u,a+0x18,2 if slot==8 else 0)
            w(u,a+0x1c,40)
            if slot>=2:continue
            k=i*2+slot
            w(u,WORLD+0xac+k*4,actor(k))
            w(u,a+0x10,actor(k))
            for off,v in [(0,0x4619e8),(4,WORLD),(0x14,1),(0x808,a),(0x34,10),(0x38,0)]:
                w(u,actor(k)+off,v)
    u.calls=[]
    def arrival(v,pc,size,d):
        sp=v.reg_read(UC_X86_REG_ESP)
        if pc==0x4482b0: # native occupation request enqueued
            v.calls.append((r(v,sp+8),r(v,sp+12)))
            ret(v,16)
        elif pc==0x420b70: # remove the map sprite on entry
            k=(r(v,sp+4)-actor(0))//0x1000
            assert 0<=k<12
            w(v,WORLD+0xac+k*4,0)
            ret(v,4)
    for pc in (0x4482b0,0x420b70):
        u.hook_add(UC_HOOK_CODE,arrival,begin=pc,end=pc)
    return u,s

def tick(u,day):
    w(u,HOURS,day*24)
    invoke(u,'we_tick',PARENT)

def orders(u):
    return [(k,r(u,actor(k)+0x50)) for k in range(12)
            if r(u,patrol(k)+8)==0 and r(u,actor(k)+0x50)]

def cycle(u):
    for day in range(6,61,6):
        w(u,HOURS,day*24)
        for base in BASES:
            u.reg_write(UC_X86_REG_ECX,WORLD)
            invoke(u,0x421800,ap(base))
        tick(u,day)
        pending=orders(u)
        tick(u,day)
        assert pending==orders(u)
        assert len({target for k,target in pending})==len(pending)
        assert len({k//2 for k,target in pending})==len(pending)
        if day%30:assert not pending
        for k,target in pending:
            city=r(u,target+0x7c)
            assert 2<=r(u,city+4)<=62 and not r(u,city+0x10)&3
            assert r(u,city+8)!=6 and not r(u,city+0x50654+(k%2)*4)
            u.reg_write(UC_X86_REG_ECX,WORLD)
            assert invoke(u,0x421050,actor(k),target)
            assert (r(u,city+4),BASES[k//2]-51)==u.calls[-1]
            assert r(u,city+0x10)&1 and r(u,patrol(k)+8)==city
            assert r(u,city+0x50654+(k%2)*4)==patrol(k)
    print('60 days at six full headquarters, completed native entries:',len(u.calls))
    assert len(u.calls)==12 and len({i for i,_ in u.calls})==12

def limited(target=3):
    u,s=setup()
    for base in BASES[1:]:
        w(u,tp(base)+0xa0,0)
    for i in range(2,63):
        if i!=target:
            w(u,tp(i)+0x10,r(u,tp(i)+0x10)|1)
    return u,s

def protected():
    u,s=limited()
    tick(u,29)
    assert not orders(u)
    tick(u,30)
    assert orders(u)==[(0,ap(3))] and not u.calls
    assert not r(u,tp(3)+0x10)&1 and not r(u,patrol(0)+8)
    # An outstanding order must survive the month boundary without a second order.
    w(u,tp(4)+0x10,4)
    tick(u,60)
    assert orders(u)==[(0,ap(3))]
    for label,city,changes in (
        ('treaty',3,lambda s:[(s+1044,1)]),
        ('war paused',3,lambda s:[(s+1272,2)]),
        ('active war',3,lambda s:[(s+1048,1)]),
        ('lost HQ',3,lambda s:[(G+96*4,1)]),
        ('no leader',3,lambda s:[(tp(63)+0xa0,0)]),
        ('garrison',3,lambda s:[(tp(3)+0x50654,patrol(2))]),
        ('militia',3,lambda s:[(s+716+3*4,1)]),
        ('player rule',3,lambda s:[(s+1336,1)]),
        ('capital',2,lambda s:[]),
        ('protected east',26,lambda s:[]),
        ('story',41,lambda s:[(G+8*4,1)]),
        ('aircraft',3,lambda s:[(patrol(k)+0x18,2) for k in (0,1)]),
        ('open siege',3,lambda s:[(MANAGER+8,1),(HEAD,HEAD+16),(HEAD+4,HEAD+16),
                                  (HEAD+16,HEAD),(HEAD+20,HEAD),(HEAD+28,0),(HEAD+40,3)]),
    ):
        u,s=limited(city)
        for address,value in changes(s): w(u,address,value)
        tick(u,30)
        assert not orders(u),label
    print('PASS first month, existing orders, HQ, war, diplomacy, garrison, ruler and story protections')

if __name__=='__main__':
    cycle(setup()[0])
    protected()
