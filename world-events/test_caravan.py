"""Native cargo departure, posted encounter, battle hook and save round trip."""
from test_expedition_native import *
import struct

HOLD, CONVOY, BATTLE = 3456, 7072, 7252


def field(u, no=1, target=8, x=20):
    a = army(no)
    actor = 0x1380000 + no*0x1000
    station(u, a, 1)
    for addr, value in ((tp(1)+0x50654+4*(no-1), 0), (WORLD+0xac+4*(no-1), actor),
                        (a+8, 0), (a+0x10, actor), (actor+0x808, a),
                        (actor+0x50, ap(target)), (actor+0x34, x), (actor+0x38, 20)):
        w(u, addr, value)
    return actor


def depart(seed=9, target=8, quantity=5, civilian=False, prefs=0, u=None):
    if u is None:
        u = ready()
    no_armies(u)
    s = state(u)
    w(u, PARENT+0x50, tp(1))
    w(u, s+8, seed)
    w(u, s+1272, prefs)
    w(u, army(1)+0x18, 3 if civilian else 0)
    w(u, r(u, army(1)+0x34), 14)
    if quantity:
        w(u, s+HOLD, 14)
        u.mem_write(s+HOLD+4+23*4, struct.pack('<HBB', 100*quantity, quantity, 1))
    field(u, target=target)
    invoke(u, 'we_tick', PARENT)
    return u, s


def goods(u, s):
    return struct.unpack('<HBB', u.mem_read(s+HOLD+4+23*4, 4))


def choose(u, s, *actions):
    w(u, HOURS, max(r(u, HOURS), r(u, s+CONVOY+12)))
    u.data.update(answers=list(actions), texts=[], selections=[], default_answer=-1)
    assert pump_ex(u), values(u, s+CONVOY, 5)
    assert not u.data['answers'], u.data['texts']
    assert [label.split(' /')[0] for label in u.data['selections'][0]] == ['전투', '협상', '도망']
    assert 'ESC' in u.data['selections'][0][2] and '%' in u.data['selections'][0][2]


# A fair departure, the roaming preference, empty cargo and a missing chief
# must never generate the extra battle. Heavy cargo raises risk on land.
for options, kind in [({'seed': 10}, 4), ({'prefs': 32}, 4), ({'quantity': 0}, 0),
                      ({'seed': 2}, 4), ({'seed': 2, 'quantity': 12}, 1)]:
    u, s = depart(**options)
    assert r(u, s+CONVOY+16) == kind, values(u, s+CONVOY, 5)
u, s = depart()
w(u, r(u, army(1)+0x34), 15)
w(u, HOURS, 2405)
pump_ex(u)
assert not u.data['battles'] and not u.data['selections']

# Company 0 camps at city 26 on day 100. Only the actual hauler suppresses
# the ordinary automatic patrol hint, not unloaded combat units.
for quantity in (0, 5):
    u, s = depart(quantity=quantity)
    actor = r(u, army(1)+0x10)
    for offset in (0x34, 0x38):
        w(u, actor+offset, r(u, ap(26)+offset))
    w(u, s+1324, 0)
    invoke(u, 'we_tick', PARENT)
    assert bool(r(u, s+1332) & (1 << 16)) == (not quantity), hex(r(u, s+1332))

# Simultaneous shipments are independent, and cargo loss never becomes a sale.
u, s = depart()
field(u, 2, 25)
w(u, s+HOLD+100, r(u, r(u, army(2)+0x34)))
u.mem_write(s+HOLD+104, struct.pack('<HBB', 300, 3, 1))
w(u, s+8, 3)
invoke(u, 'we_tick', PARENT)
w(u, HOURS, 2405)
choose(u, s, 1)
assert r(u, s+CONVOY+16) == 4 and r(u, s+CONVOY+36) == 2
w(u, s+8, 9)
choose(u, s, -1)
assert r(u, s+CONVOY+36) == 4 and goods(u, s) == (500, 5, 1)
assert struct.unpack('<HBB', u.mem_read(s+HOLD+104, 4)) == (200, 2, 1)
assert not any(u.mem_read(s+4720, 584))

# Invalid actions are removed immediately. ESC resolves one escape roll.
u, s = depart(civilian=True)
start = r(u, CASH[0])
w(u, CASH[0], 2499)
w(u, s+8, 9)
choose(u, s, 0, 0, -1)
assert [len(row) for row in u.data['selections']] == [3, 2, 1]
assert not u.data['battles'] and not r(u, s+BATTLE)
assert r(u, CASH[0]) == 2499 and r(u, s+CONVOY+16) == 4 and goods(u, s) == (400, 4, 1)
u, s = depart(civilian=True)
choose(u, s, 0, 0)
assert r(u, CASH[0]) == start-2500 and goods(u, s) == (500, 5, 1)
assert r(u, s+CONVOY+16) == 4
actor = r(u, army(1)+0x10)
w(u, actor+0x50, ap(25))
shift(u, 1)
invoke(u, 'we_tick', PARENT)
assert r(u, s+CONVOY+16) == 4 and r(u, CASH[0]) == start-2500
station(u, army(1), 25)
invoke(u, 'we_tick', PARENT)
assert values(u, s+CONVOY, 5) == [14, 25, 0, 0, 0]

# Flight rolls once, books no sale and clears the last lost lot completely.
for seed, quantity, remain in [(9, 5, 4), (10, 5, 5), (3, 1, 0)]:
    u, s = depart(quantity=quantity, civilian=True)
    w(u, s+8, seed)
    choose(u, s, 2)
    assert goods(u, s) == (remain*100, remain, int(bool(remain)))
    assert r(u, s+HOLD) == (14 if remain else 0)
    assert not u.data['battles'] and r(u, CASH[0]) == start

# A civilian uses the nearby escort. A combat carrier defends itself.
u, s = depart(civilian=True)
field(u, 2, 8, 23)
choose(u, s, 0, 0)
assert not u.data['battles'] and r(u, CASH[0]) == start-2500
u, s = depart()
u.data['battle_fail'] = True
choose(u, s, 0, 0)
assert not r(u, s+BATTLE) and goods(u, s) == (500, 5, 1) and r(u, CASH[0]) == start-1500
for seed, target, kind, profile, result in [(9, 8, 1, 24, 3), (3, 25, 2, 28, 1), (3, 7, 3, 26, 2)]:
    u, s = depart(seed=seed, target=target, civilian=(kind == 2))
    assert r(u, s+CONVOY+16) == kind, values(u, s+CONVOY, 5)
    if kind == 2:
        field(u, 2, target, 22)
    choose(u, s, 0)
    a, packed = u.data['battles'][-1]
    assert a == army(2 if kind == 2 else 1) and packed // 256 == profile and 5 <= packed % 256 <= 90
    assert r(u, s+BATTLE) == 1
    w(u, G+81*4, result)
    invoke(u, 'we_tick', PARENT)
    invoke(u, 'we_tick', PARENT)
    assert not r(u, s+BATTLE) and not r(u, G+81*4)
    assert goods(u, s) == ((500, 5, 1) if result == 3 else (300, 3, 1))
    assert pump_ex(u) and r(u, s+CONVOY+16) == 4
    assert len(u.data['battles']) == 1
print('PASS caravan routes, three enemy profiles, escort, preparation rollback, negotiation, flight and battle outcomes')

from test_expedition_save import ready_save, save, load
u, s = depart(u=ready_save())
route = values(u, s+CONVOY, 5)
assert route == [14, 1, 8, 2402, 1] and save(u)
u.mem_write(s+CONVOY, bytes(20))
load(u)
assert values(u, state(u)+CONVOY, 5) == route
choose(u, state(u), 0)
assert save(u)
load(u)
s = state(u)
assert not r(u, s+BATTLE) and r(u, s+CONVOY+16) == 1
choose(u, s, 0)
w(u, G+81*4, 1)
assert save(u)
load(u)
assert r(u, state(u)+BATTLE) == 1
invoke(u, 'we_tick', PARENT)
assert goods(u, state(u)) == (300, 3, 1) and not r(u, state(u)+BATTLE)
assert save(u)
load(u)
invoke(u, 'we_tick', PARENT)
assert goods(u, state(u)) == (300, 3, 1)
print('PASS caravan appendix, interrupted combat, pending result and settled loss reload')

# Boundary rolls on the actual departure hook. The synthetic towns are three
# tiles apart so town 7 is the last near destination from town 1.
for dest, units, days, guilds, militia, risk, kind in (
    (6, 5, 0, 0, 0, 16, 1), (7, 5, 0, 0, 0, 32, 3), (7, 5, 10, 0, 0, 16, 1),
    (8, 5, 0, 0, 0, 30, 1), (8, 5, 0, 2, 1, 14, 1), (8, 5, 0, 3, 3, 5, 1),
    (8, 12, 0, 0, 0, 45, 1), (25, 5, 0, 0, 0, 52, 2),
    (25, 24, 0, 0, 0, 75, 2), (27, 24, 0, 0, 0, 85, 2)):
    for roll, expected in ((risk-1, kind), (risk, 4)):
        u=ready()
        s=state(u)
        shift(u, days)
        w(u,s+7068,guilds | guilds << (2*(r(u,tp(dest)+8)-1)))
        for city in (1, dest):w(u,s+716+city*4,militia)
        u,s=depart(seed=seed_for(roll),target=dest,quantity=units,civilian=units>18,u=u)
        assert r(u,s+CONVOY+16)==expected,(dest,units,days,roll,values(u,s+CONVOY,5))
print('PASS ten-day hot zones, distance, cargo tiers, militia, investment, risk floor and cap')

for dest,foe,rate,loss,bounty in ((8,'산적',5,40,3500),(25,'해적',8,65,6000),(7,'용병단',10,55,8000)):
    for escort in (False,True):
        u,s=depart(seed=3,target=dest,civilian=True)
        if escort:field(u,2,dest,22)
        choose(u,s,1)
        fight,pay,escape=u.data['selections'][0]
        assert foe in u.data['texts'][0][1]
        assert ('호위 할인' in pay)==escort
        assert f'{loss-15*escort}%' in escape
        assert r(u,CASH[0])==start-(rate-2*escort)*500
        assert goods(u,s)==(500,5,1)
        if escort:assert f"{bounty:,}" in fight
        for roll, remaining in ((loss-15*escort-1,4),(loss-15*escort,5)):
            u,s=depart(seed=3,target=dest,civilian=True)
            if escort:field(u,2,dest,22)
            w(u,s+8,seed_for(roll))
            choose(u,s,-1)
            assert goods(u,s)==(remaining*100,remaining,1)
            assert r(u,CASH[0])==start
    u,s=depart(seed=3,target=dest,u=ready_save())
    choose(u,s,0)
    w(u,G+81*4,3)
    assert save(u)
    load(u)
    invoke(u,'we_tick',PARENT)
    s=state(u)
    assert r(u,CASH[0])==start+bounty and goods(u,s)==(500,5,1)
    assert values(u,s+CONVOY+8,3)==[0,bounty,5]
    assert save(u)
    load(u)
    invoke(u,'we_tick',PARENT)
    assert pump_ex(u) and f'현상금 {bounty:,}겔더' in u.data['texts'][-1][1]
    assert save(u)
    load(u)
    invoke(u,'we_tick',PARENT)
    assert r(u,CASH[0])==start+bounty and r(u,state(u)+CONVOY+16)==4

# Older wins used due as an absolute hour, not a reward.
u,s=depart(u=ready_save())
w(u,s+CONVOY+16,5)
assert save(u)
load(u)
assert pump_ex(u) and '현상금' not in u.data['texts'][-1][1]
assert r(u,CASH[0])==start

# Gold above the purse limit waits in existing reward credit. The bounty
# scales with cost, is capped, and is not reported as a sale.
u,s=depart(seed=3,target=7,quantity=18)
u.mem_write(s+HOLD+4+23*4,struct.pack('<HBB',12000,18,1))
w(u,CASH[0],2000000000)
choose(u,s,0)
assert '현상금 100,000' in u.data['selections'][0][0]
w(u,G+81*4,3)
invoke(u,'we_tick',PARENT)
assert r(u,CASH[0])==2000000000 and r(u,s+484)==100000
assert not any(u.mem_read(s+4720,584))
print('PASS foe-specific fees, escort and escape, bounty paid once across three reloads, legacy wins')
