"""Exercise the actual empty-garrison arrival hook with real assignment frames.
The mock battle factory records the stage/profile and can reject a launch.
"""
from test_expedition_native import *

HEADQUARTERS=(63,65,66,67,69,71)
CAPITALS=(2,7,16,19,27,31,40,46,53,57)
ACTOR=0x13d4000
SP=0x13d8000

def setup_front(k):
    u=ready()
    s=state(u)
    city=(HEADQUARTERS+CAPITALS)[k]
    t=tp(city)
    w(u,G+10*4,10)
    w(u,t+8,city-51 if k<6 else k-4)
    w(u,t+0x10,14)
    w(u,ap(city)+0x14,0)
    w(u,PARENT,0x461954)
    w(u,PARENT+0x50,WORLD)
    w(u,ACTOR+0x808,army(1))
    station(u,army(1),1)
    w(u,tp(1)+0x50654,0)
    w(u,army(1)+8,0)
    w(u,army(1)+0x10,ACTOR)
    w(u,WORLD+0xac,ACTOR)
    u.attached=False
    def edge(u,pc,size,data):
        if pc==0x421050:
            u.attached=True
            u.reg_write(UC_X86_REG_EAX,1)
            ret(u,8)
    u.hook_add(UC_HOOK_CODE,edge)
    return u,s,city

def arrive(u,city,answer=0):
    u.attached=False
    u.data.update(answers=[answer],default_answer=-1)
    u.reg_write(UC_X86_REG_EBX,ap(city))
    u.reg_write(UC_X86_REG_EDI,ACTOR)
    u.reg_write(UC_X86_REG_ESI,PARENT)
    u.reg_write(UC_X86_REG_ESP,SP)
    u.emu_start(0x41b28f,0x41b61f,count=500000)
    assert u.reg_read(UC_X86_REG_EIP)==0x41b61f
    assert u.reg_read(UC_X86_REG_ESP)==SP and not (r(u,G+82*4)&0x80000000)
    return u.attached

def gates(u,s,k):return u.mem_read(s+4624+k,1)[0]
def resolve(u,result):
    w(u,G+81*4,result)
    invoke(u,'we_tick',PARENT)
    assert not r(u,G+81*4)

# Movement alone is a visit. A capital assault is ordered in the imperial atlas.
for k in range(6,16):
    u,s,city=setup_front(k)
    for crown in (0,1,2):
        w(u,s+1040,crown)
        for kind in (0,1,2,3):
            w(u,army(1)+0x18,kind)
            u.mem_write(s+4624+k,bytes([kind]))
            assert arrive(u,city) and arrive(u,city),(city,crown,kind)
            assert u.data['answers']==[0] and not u.data['battles']
            assert gates(u,s,k)==kind and not r(u,s+392)
            assert not u.mem_read(s+1336+k-6,1)[0]
print('PASS 10 capitals, all four army types, before and after declaration, repeat entry, no siege credit')

for k in range(6):
    u,s,city=setup_front(k)
    assert not arrive(u,city,1) and not u.data['battles']
    for stage in range(3):
        assert not arrive(u,city) and r(u,s+392)
        assert len(u.data['battles'])==stage+1
        assert gates(u,s,k)==stage
        resolve(u,3)
        assert gates(u,s,k)==stage+1 and not r(u,s+392)
    assert arrive(u,city) and arrive(u,city)
    assert len(u.data['battles'])==3
    assert len(set(b[1] for b in u.data['battles']))==3
    assert r(u,G+96*4)&(1<<k)
    print('PASS all 3 gates and peaceful return',city)

u,s,city=setup_front(1)
w(u,army(1)+0x18,3)
assert invoke(u,'we_siege_arrive',PARENT,army(1),tp(city))==0
w(u,army(1)+0x18,0)
u.data['battle_fail']=True
assert not arrive(u,city) and not r(u,s+392)
u.data['battle_fail']=False
for result in (3,1,2):
    assert not arrive(u,city)
    resolve(u,result)
    assert gates(u,s,1)==1
print('PASS civilian bypass, failed launch, defeat and retreat')

u,s,city=setup_front(0)
enemy=0x1180000
for a,v in [(enemy,12),(enemy+4,tp(city)),(enemy+8,tp(3)),(enemy+0x14,1),(enemy+0x1c,3),(tp(3)+0x50654,enemy)]:w(u,a,v)
assert not arrive(u,city) and not u.data['battles']
w(u,tp(3)+0x50654,0)
w(u,enemy+8,tp(city))
invoke(u,'we_raid_contact',army(1),enemy)
w(u,enemy+8,0)
invoke(u,'we_raid_win',enemy)
invoke(u,'we_raid_win',enemy)
assert gates(u,s,0)==1
w(u,G+94*4,0x43504e31)
w(u,G+96*4,1)
assert arrive(u,city) and gates(u,s,0)==3 and not u.data['battles']
print('PASS locked HQ, native victory credit and old-save occupation')

# Fighting an actual occupier before declaration must not advance a later
# conquest. Existing victories from a saved campaign stay intact.
u,s,city=setup_front(6)
u.mem_write(s+4624+6,b'\x01')
for crown in (0,1):
    w(u,s+1040,crown)
    for a,v in [(enemy,12),(enemy+4,tp(63)),(enemy+8,tp(city)),(enemy+0x14,1),(enemy+0x1c,3)]:w(u,a,v)
    invoke(u,'we_raid_contact',army(1),enemy)
    w(u,enemy+8,0)
    invoke(u,'we_raid_win',enemy)
    assert gates(u,s,6)==1+crown
    assert arrive(u,city) and gates(u,s,6)==1+crown and not u.data['battles']
print('PASS real garrison credit only after declaration, partial siege retained on entry')

u,s,city=setup_front(14)
w(u,G+10*4,2)
assert arrive(u,city) and not u.data['battles']
print('PASS active story keeps native entry')

