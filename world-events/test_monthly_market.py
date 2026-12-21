"""Monthly totals through the compiled F7 settlement path. Amounts in 100 gelder."""
from test_expedition_native import (CASH, HOURS, PARENT, army, invoke, no_armies,
                                     r, ready, shift, state, station, tp, w)
import struct

u = ready()
s = state(u)
a = army(1)
no_armies(u)
w(u, r(u, a+0x34), 14)
w(u, tp(1)+0x10, 3)
w(u, tp(8)+0x10, 0)
w(u, HOURS, 360*24-1)
ledger = s+4720


def visit(city):
    station(u, a, city)
    w(u, PARENT+0x50, tp(city))


def trade(*choices):
    service = 2 if r(u, PARENT+0x50) == tp(1) else 0
    u.data.update(answers=[service, *choices], default_answer=-1, selections=[], texts=[])
    before = r(u, CASH[0])
    assert invoke(u, 'we_city_services', PARENT)
    assert not u.data['answers'], (choices, u.data['selections'], u.data['texts'])
    change = r(u, CASH[0])-before
    assert change % 100 == 0
    return change//100


def record(month, good=0):
    base = ledger+(month-1)%2*292
    assert r(u, base) == month
    return tuple(r(u, base+offset+4*good) for offset in (4, 100, 196))


def cargo(good=0):
    return struct.unpack('<HBB', u.mem_read(s+3460+4*good, 4))


def snapshot():
    return (r(u, CASH[0]), bytes(u.mem_read(s+3456, 1168)), bytes(u.mem_read(ledger, 584)))


visit(1)
assert not trade(0, 0, 1, 1)
first = -trade(0, 0, 1, 0, -1)
second = -trade(0, 0, 0, 0, -1)
paid = first+second
assert first > 0 and second > 0 and first != 5*second
assert cargo() == (paid, 6, 1)
assert bytes(u.mem_read(ledger, 584)) == bytes(584)
visit(8)
before = snapshot()
assert not trade(1, 0, 1, 1) and snapshot() == before
w(u, CASH[0], 1999999900)
full = snapshot()
assert not trade(1, 0, 1, 0) and snapshot() == full
w(u, CASH[0], before[0])

# At the final hour of December the original blended cost is split exactly.
revenue = trade(1, 0, 1, 0)
sold = paid*5//6
assert record(12) == (5, revenue, sold) and revenue > sold
assert cargo() == (paid-sold, 1, 1)
assert not any(u.mem_read(ledger, 292))
w(u, HOURS, 360*24)
before = snapshot()
assert not trade(1, 0, 0, 1) and snapshot() == before
last = trade(1, 0, 0, 0)
assert record(13) == (1, last, paid-sold) and last > 0
assert cargo() == (0, 0, 0)
assert record(12) == (5, revenue, sold)
assert record(12)[2]+record(13)[2] == paid
print('PASS mixed purchases, rejected credit, cancel, December/January rollover and exact partial basis')

# A same-city loss and repeated partial sales accumulate in the second row.
spices = -trade(0, 1, 1, 0, -1)
proceeds = trade(1, 0, 0, 0)
assert record(13, 1) == (1, proceeds, spices//5)
assert cargo(1) == (spices-spices//5, 4, 8)
proceeds += trade(1, 0, 1, 0)
assert record(13, 1) == (5, proceeds, spices) and 0 < proceeds < spices
assert record(13) == (1, last, paid-sold)
assert record(12, 1) == (0, 0, 0)
print('PASS multiple goods, repeated sales, losses, and previous-month isolation')

# Skip February entirely. The stale January slot changes only on a March sale.
shift(u, 60)
cost = -trade(0, 0, 0, 0, -1)
before = snapshot()
assert not trade(1, 0, 0, 1) and snapshot() == before
assert record(13, 1) == (5, proceeds, spices)
march = trade(1, 0, 0, 0)
assert record(15) == (1, march, cost) and march > 0
assert all(record(15, g) == (0, 0, 0) for g in range(1, 24))
assert record(12) == (5, revenue, sold)
print('PASS skipped month, stale slot replacement and atomic cancellation')

# A full column in another commodity must reject a sale before crediting cash.
assert trade(0, 0, 0, 0, -1) < 0
for offset in (4, 100, 196):
    row = [1, 1, 1]
    row[(offset-4)//96] = 0xffffffff-r(u, ledger+offset)
    for col, amount in zip((4, 100, 196), row):
        w(u, ledger+col+23*4, amount)
    before = snapshot()
    assert not trade(1, 0, 0, 0) and snapshot() == before
print('PASS aggregate overflow rejection preserves cash, goods, quotes and journal')
