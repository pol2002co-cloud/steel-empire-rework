"""Exercise compiled research, forge, workshop and queue menus in the native fixture."""
from test_expedition_native import *


def city(gold=10000000):
    u = ready()
    w(u, CASH[0], gold)
    w(u, PARENT+0x50, tp(1))
    return u, state(u)


def service(u, kind, *choices):
    building = tp(1)+0x53000+(kind-1)*0x300
    w(u, building+4, tp(1))
    u.data['answers'] = list(choices)
    assert invoke(u, 'we_building_services', PARENT, building)
    assert not u.data['answers'], (u.data['answers'], u.data['selections'][-4:])


u, s = city(300000)
service(u, 17, 1, 1, 0, 3, 0)
assert not r(u,s+540) and r(u,CASH[0]) == 300000
service(u, 17, 1, 1, 0, 3, 1)
assert r(u,s+1272)&64 and r(u,CASH[0]) == 200000
u = clone_runtime(u)
advance(u, 5)
assert r(u,s+492) == 1 and r(u,s+540) == 1 and not r(u,CASH[0])
advance(u, 7)
assert r(u,s+492) == 2 and not r(u,s+540) and not r(u,CASH[0])
w(u,CASH[0],1000000)
advance(u, 1)
assert r(u,CASH[0]) == 1000000
print('PASS automatic research, cancel, cloned runtime, exact payment, stop on shortage')

u, s = city()
service(u, 17, 1, 1, 0, 3, 1)
service(u, 17, 1, 1, 1)
advance(u, 5)
assert r(u,s+492) == 1 and not r(u,s+540) and r(u,CASH[0]) == 9900000
u, s = city()
w(u, s+492, 2)
service(u, 17, 1, 1, 0, 3, 1)
w(u, tp(1)+0x53000+2*0x300+8, 2)
advance(u, 10)
assert r(u,s+492) == 3 and not r(u,s+540) and r(u,CASH[0]) == 9600000
u, s = city(15000000)
w(u, s+492, 8)
w(u, s+476, 15)
service(u, 17, 1, 1, 0, 3, 1)
advance(u, 60)
advance(u, 60)
assert r(u,s+492) == 10 and not r(u,s+540) and not r(u,CASH[0]) and not r(u,s+476)
print('PASS stop after current level, government gate, materials and level cap')

def instant(options):
    return next(i for i,text in enumerate(options) if '즉시' in text)


u, s = city()
u.data['answer_for'] = instant
service(u,17,1,1,0,-1)
pos = instant(u.data['selections'][-1])
service(u,17,1,1,0,pos,1)
assert r(u,s+492) == 1 and not r(u,s+540) and r(u,CASH[0]) == 9700000
service(u,17,1,0,0,-1)
pos = instant(u.data['selections'][-1])
service(u,17,1,0,0,pos,0)
assert r(u,s+16) == 1<<14 and r(u,CASH[0]) == 9460000 and r(u,CASH[1]) == 99980
advance(u, 20)
assert r(u,s+492) == 1 and r(u,s+16) == 1<<14
print('PASS instant military and doctrine research, no deferred duplicate')

u, s = city(40000)
w(u,s+12,7)
service(u,7,1,0,4,2,0)
assert not r(u,s+328) and r(u,CASH[0]) == 40000
service(u,7,1,0,4,2,1)
assert r(u,s+328) == 1 and r(u,s+332) == r(u,HOURS)//24
assert [r(u,p) for p in CASH] == [0,99980,99990]
u.data['full'].add('give_machine')
assert pump_ex(u) and r(u,s+328) == 1
u.data['full'].clear()
advance(u,1)
assert pump_ex(u) and not r(u,s+328)
assert u.data['grants'].count(('give_machine',(tp(1),6))) == 1
assert [r(u,p) for p in CASH] == [0,99980,99990]
print('PASS instant forge, cancellation, full workshop and single delivery')

def garage():
    u,s = city(2000000)
    m = 0x1418000
    h = m+0x400
    ring(u,h,[m],h+16)
    w(u,tp(1)+0x50a64,h)
    w(u,tp(1)+0x50a68,1)
    u.mem_write(m+12,b'GOBLIN MK2\0')
    for off,v in ((4,6),(0x54,900),(0x58,1000),(0x5c,127),(0x6c,77)):
        w(u,m+off,v)
    return u,m


u,m = garage()
service(u,19,1,0,2,0)
assert r(u,CASH[0]) == 2000000 and not r(u,m+40)
service(u,19,1,0,2,1)
assert r(u,CASH[0]) == 1300000 and r(u,m+40) == 0x52574b03
v,other = garage()
for _ in range(3):
    service(v,19,1,0,0)
assert u.mem_read(m,0x70) == v.mem_read(other,0x70)
print('PASS batch enhancement matches three single upgrades and respects alloy')

u,s = city()
q = s+3416
u.mem_write(q,bytes([1,1,2,0,2,1,4,0,3,1,5,0]))
service(u,7,4,2,2)
assert list(u.mem_read(q,12)) == [3,1,5,0,1,1,2,0,2,1,4,0]
print('PASS parts priority and stable remaining order')
