"""Guild prices and earned fame through the integrated F7 exchange."""
import re
import struct
from test_expedition_native import CASH, HOURS, PARENT, army, invoke, no_armies, r, ready, state, station, tp, w

u = ready()
s = state(u)
a = army(1)
guild = s+7068
no_armies(u)
w(u, r(u, a+0x34), 14)
w(u, HOURS, 0)
w(u, tp(8)+8, 8)
w(u, tp(8)+0x10, 0)


def visit(city):
    station(u, a, city)
    w(u, PARENT+0x50, tp(city))


def trade(*choices):
    service = 2 if r(u, PARENT+0x50) == tp(1) else 0
    u.data.update(answers=[service, *choices], default_answer=-1, selections=[], texts=[])
    cash = r(u, CASH[0])
    assert invoke(u, 'we_city_services', PARENT)
    assert not u.data['answers'], (choices, u.data['selections'])
    return r(u, CASH[0])-cash


def quotes():
    trade(2, 0, -1)
    return [tuple(map(int, re.findall(r'\d+', line))) for line in u.data['selections'][2][:2]]


visit(1)
# Day zero Forum silk is 66% before fees. Spices come from another region.
for network in (0, 1):
    w(u, s+20, network<<15)
    w(u, guild, 0)
    imported = quotes()[1]
    for level in range(4):
        w(u, guild, level)
        silk, spices = quotes()
        expected = (120*(86-level)*(95 if network else 100)+9999)//10000
        assert silk == (100*expected, 7900) and spices == imported, (silk, spices)
u.mem_write(s+4356, b'\xfb')
low_ask = quotes()[0][0]
u.mem_write(s+4356, b'\x05')
assert quotes()[0][1] < low_ask
u.mem_write(s+4356, b'\0')
print('PASS producer-only rebates, network stacking and full pressure spread')

# Buy five in the Forum then top up locally. A profitable sale at the last
# purchase city earns nothing. An actual trip to a third city earns fame.
paid = -trade(0, 0, 1, 0, -1)
visit(8)
paid -= trade(0, 0, 0, 0, -1)
assert struct.unpack('<HBB', u.mem_read(s+3460, 4)) == (paid//100, 6, 8)
assert trade(1, 0, 0, 0) > paid//6 and r(u, guild) == 3
visit(1)
assert 0 < trade(1, 0, 0, 0) < paid//6 and r(u, guild) == 3
w(u, tp(7)+8, 8)
w(u, tp(7)+0x10, 0)
visit(7)
assert trade(1, 0, 0, 0) > paid//6 and r(u, guild) == (1<<22)|3
assert not trade(1, 0, 0, 1) and r(u, guild) == (1<<22)|3
w(u, CASH[0], 1999999900)
assert not trade(1, 0, 0, 0) and r(u, guild) == (1<<22)|3
w(u, CASH[0], 1000000)
w(u, guild, (1022<<22)|3)
assert trade(1, 0, 1, 0) and r(u, guild) == (1023<<22)|3
assert not r(u, s+3456)
print('PASS mixed origin, loss, partial profit, cancellation, credit failure and fame cap')

# A day-60 imported medal bid gains 20 percentage points in a tier-3 market.
visit(1)
w(u, HOURS, 60*24)
w(u, s+3456, 14)
u.mem_write(s+3460+23*4, struct.pack('<HBB', 300, 1, 27))
for level, bid in ((2, 73700), (3<<14, 73700), (3, 81800)):
    w(u, guild, level)
    trade(1, -1)
    assert f'매각 {bid:,}겔더' in u.data['selections'][2][0]
w(u, HOURS, 70*24)
trade(1, -1)
assert '매각 65,600겔더' in u.data['selections'][2][0]
w(u, HOURS, 60*24)
assert trade(1, 0, 0, 0) == 81800 and r(u, guild) == (1<<22)|3
print('PASS regional tier, festival expiration and settlement at the advertised premium')
