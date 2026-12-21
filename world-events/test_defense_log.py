"""Exercise the native result callbacks, saved history and read-only replay paths."""
import struct
from test_expedition_save import (ready_save, save, load, state, invoke, station, army,
                                  tp, r, w, G, HOURS, CASH, SAVE_BYTES, PARENT)

RAID, RETAKE, LOOT, HOME, INTERCEPT = range(1, 6)
WIN, UNIT, FELL, EXPIRED = 1, 2, 4, 8
LOG = 5304
EMPTY = (0, 0, 0, 0, 0, 0)


def entry(u, city, row=0):
    return struct.unpack('<IIBBBB', u.mem_read(state(u)+LOG+city*24+row*12, 12))


def prepare():
    u = ready_save()
    s = state(u)
    for c in (25, 63, 71):
        u.mem_write(tp(c)+0x50654, bytes(60))
    w(u, tp(25)+8, 3)
    w(u, tp(25)+0x10, 64)
    w(u, s+816, 2)
    w(u, HOURS, 100*24)
    return u, s


def settle(u, result, band=0):
    s = state(u)
    w(u, s+392, 1)
    w(u, s+976, int(not band))
    w(u, s+4712, band)
    w(u, s+SAVE_BYTES+28, 1)
    w(u, G+81*4, result)
    invoke(u, 'we_test_progress')
    assert not r(u, s+392)


def alert(u, foe, end=107):
    s = state(u)
    w(u, s+968, 25)
    w(u, s+972, end)
    w(u, s+1304, foe)


def invasion():
    u, s = prepare()
    station(u, army(1), 25)
    alert(u, 1)
    w(u, HOURS, 107*24)
    invoke(u, 'we_tick', PARENT)
    fallen = (107, 0, 1, RAID, 0x1a, FELL|EXPIRED|UNIT)
    assert entry(u, 25) == fallen, entry(u, 25)
    assert r(u, s+1312) == 25 and not r(u, s+968)
    invoke(u, 'we_tick', PARENT)
    assert entry(u, 25, 1) == EMPTY
    alert(u, 1, 114)
    settle(u, 2)
    failed = (107, 0, 1, RETAKE, 0x1a, FELL|UNIT)
    assert entry(u, 25) == failed and entry(u, 25, 1) == fallen
    assert save(u, 1)
    w(u, HOURS, 108*24)
    alert(u, 1, 115)
    settle(u, 3)
    won = (108, 0, 1, RETAKE, 0x1a, WIN|UNIT)
    assert entry(u, 25) == won and entry(u, 25, 1) == failed
    assert r(u, tp(25)+8) == 3 and not r(u, s+1312)
    bank = r(u, CASH[0])
    invoke(u, 'we_test_progress')
    assert r(u, CASH[0]) == bank and entry(u, 25, 1) == failed
    assert save(u, 0)
    for slot, first, second in ((1,failed,fallen), (0,won,failed), (1,failed,fallen)):
        load(u, slot)
        assert entry(u, 25) == first and entry(u, 25, 1) == second
        assert entry(u, 26) == EMPTY
    print('PASS timed invasion, failed and successful retake, newest two, save/load and no replay')


def militia():
    u, s = prepare()
    alert(u, 0)
    settle(u, 3)
    assert entry(u, 25) == (100, 0, 0, RAID, 10, WIN)
    alert(u, 0, 100)
    invoke(u, 'we_tick', PARENT)
    rank = r(u, s+816)
    assert entry(u, 25) == (100, 0, 0, RAID, 2+4*rank, EXPIRED|(WIN if rank==2 else 0))
    alert(u, 3)
    settle(u, 3)
    assert entry(u, 25) == (100, 0, 3, RAID, 5*rank, WIN)
    alert(u, 0)
    w(u, s+1060, 1)  # Local militia takes the field.
    settle(u, 2)
    assert entry(u, 25) == (100, 0, 0, RAID, rank+4*(rank-1), 0)
    assert r(u, s+816) == rank-1 and not r(u, s+968)
    print('PASS local automatic and direct defense, allied raid victory')


def remnants():
    u, s = prepare()
    w(u, G+94*4, 0x43504e31)
    w(u, G+96*4, 33)
    w(u, s+816, 1)
    w(u, CASH[0], 1000000)
    def raid(faction, day, stage):
        w(u, HOURS, day*24)
        u.mem_write(s+4640+12*faction, struct.pack('<III', day,25,stage))
        invoke(u, 'we_remnant_tick', s)
    raid(0, 100, 2)
    assert entry(u, 25) == (100, 20000, 1, LOOT, 5, 0)
    invoke(u, 'we_remnant_tick', s)
    assert entry(u, 25, 1) == EMPTY and r(u, CASH[0]) == 980000
    station(u, army(1), 25)
    raid(5, 100, 2)
    assert entry(u, 25) == (100, 0, 6, LOOT, 0x15, WIN|UNIT)
    station(u, army(1), 71)
    w(u, HOURS, 108*24)
    invoke(u, 'we_remnant_tick', s)
    assert entry(u, 63) == (108, 0, 1, HOME, 0, FELL)
    assert entry(u, 71) == (108, 0, 6, HOME, 0x10, WIN|UNIT)
    assert r(u, G+96*4) == 32
    assert save(u)
    load(u)
    invoke(u, 'we_remnant_tick', state(u))
    assert entry(u, 63, 1) == EMPTY and entry(u, 71, 1) == EMPTY
    assert entry(u, 25, 1)[1] == 20000
    s = state(u)
    u.mem_write(s+4640+12*5, struct.pack('<III', 120,25,3))
    settle(u, 2, 6)
    assert entry(u, 71)[2:4] == (6, INTERCEPT)
    settle(u, 3, 6)
    assert entry(u, 71)[5]&WIN and not entry(u, 71, 1)[5]&WIN
    print('PASS capped loss, blocked pirate raid, HQ loss, defense, interception and reload')


if __name__ == '__main__':
    invasion()
    militia()
    remnants()
