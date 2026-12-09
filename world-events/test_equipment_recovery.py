"""Regression coverage for mounted stats, ordinary vehicles and delivery recovery."""
from test_world_event_actions import (
    ARMY, HERO, UC_HOOK_CODE, call, cdecl, machine_stock, r, ret, w,
)
from test_world_event_simple import (
    PARENT, army, fresh, fulfill, invoke, simple_card, slot, status, tp,
)


def ordinary_mounts():
    # All regular stock types, including late-game airframes.
    for model in (*range(1, 17), 22, 23, 24):
        u, _, nodes = machine_stock([model])
        machine = r(u, nodes[0]+8)
        kind = 2 if model <= 5 or model >= 22 else 1
        job = 9 if kind == 2 else 10
        slots = 0x13a3000
        for off, value in ((0x28, ARMY), (0x30, 0), (0x38, 1<<job)):
            w(u, slots+off, value)
        w(u, ARMY+0x18, kind)
        pos = r(u, 0x461750)
        w(u, ARMY+0x60+pos*4, HERO)
        w(u, HERO+0x38, job)
        w(u, HERO+0x44, 2)  # Older editor left the old conscript mask.
        w(u, HERO+0x64, 304)
        w(u, machine+0x80, 999)
        u.hook_add(UC_HOOK_CODE, lambda uc,*_:ret(uc,16),
                   begin=0x4056d0, end=0x4056d0)
        assert call(u, 0x417f90, 0, 1<<job, this=slots) == 1
        assert call(u, 0x417c80, machine, this=slots) == 1
        assert r(u, ARMY+0x3c) == machine and r(u, machine+0x8c) == HERO
        assert r(u, HERO+0x64) == 1303
        cdecl(u, 0x416970, machine)
        assert r(u, HERO+0x64) == 304


def delivery_recovery():
    for boarded in (False, True):
        u=fresh()
        event=simple_card(u,37)
        assert invoke(u,'we_test_accept',PARENT,0,0)
        fulfill(u,event)
        a,m=army(4),0x13ac000
        chief=r(u,a+0x34)
        w(u,a+0x18,2)
        for i in range(6):w(u,a+0x60+i*4,0)
        w(u,a+0x1c,1)
        w(u,a+0xfc,chief)
        w(u,m+0x8c,chief)
        if boarded:
            spare=m+0x200
            w(u,a+0x3c+4*4,spare)
            w(u,a+0x20,2)
        index=0x50654+(r(u,a+0x14)-1)*4
        origin=tp(slot(u)[2])
        assert status(u)==3 and r(u,origin+index)==a
        if not boarded:
            w(u,tp(1)+index,army(3))
            assert not invoke(u,'we_test_claim',PARENT,0)
            assert r(u,a+0x3c)==m and r(u,origin+index)==a
            w(u,tp(1)+index,0)
        assert invoke(u,'we_test_claim',PARENT,0)==1
        assert not status(u) and not r(u,a+0x3c) and r(u,a+0x34)==chief
        assert r(u,a+8)==(origin if boarded else tp(1))
        assert r(u,tp(1)+index)==(0 if boarded else a)
        assert r(u,origin+index)==(a if boarded else 0)
        if boarded:
            u.data['answers']=[1]
            assert invoke(u,'we_air_return',PARENT,a)==0
            assert r(u,a+8)==origin
            u.data['answers']=[0]
            assert invoke(u,'we_air_return',PARENT,a)==1
            assert not r(u,origin+index) and r(u,tp(1)+index)==a
            assert r(u,a+0x3c+4*4)==spare and r(u,a+0xfc)==chief


def loaded_stat_recovery():
    u=fresh()
    a=army(3)
    chief=r(u,a+0x34)
    m=0x13ac000
    manager,templates=0x13b0000,0x1300000
    w(u,0x4880e8,manager)
    w(u,manager,255)
    w(u,manager+4,templates)
    w(u,templates+(r(u,chief)-1)*0x4e4+0x64,60)
    w(u,a+0x4c,m)
    w(u,m+0x8c,chief)
    w(u,m+0x80,(-5)&0xffffffff)
    w(u,chief+0x64,(-695)&0xffffffff)
    invoke(u,'we_loaded_equipment',a)
    assert r(u,chief+0x64)==55
    w(u,m+0x80,(-999)&0xffffffff)
    w(u,chief+0x64,(-695)&0xffffffff)
    invoke(u,'we_loaded_equipment',a)
    assert r(u,chief+0x64)==(-695)&0xffffffff
    cdecl(u,0x416970,m)
    assert r(u,chief+0x64)==304


ordinary_mounts()
delivery_recovery()
loaded_stat_recovery()
print('PASS: 19 regular stock types, legacy crew eligibility, +999 mount and dismount, Dragon delivery and existing stranded air rescue')
