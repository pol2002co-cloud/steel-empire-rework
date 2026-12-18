"""Run native battle settlement, jail confirmations and save/load without live slots."""
from test_expedition_save import ready_save, save, load, state, invoke, w, r, CASH, HOURS, G, SAVE_BYTES, PARENT, tp, shift

u = ready_save(heroes=0, generics=0)
s = state(u)
prison = 0xffffffff

def finish(index, result):
    w(u, s+468, index+1)
    w(u, s+392, 1)
    w(u, s+SAVE_BYTES+7*4, 1)
    w(u, G+81*4, result)
    invoke(u, 'we_test_progress')
    assert not r(u, s+468) and not r(u, s+392)

def personnel(*answers):
    w(u, PARENT+0x50, tp(1))
    u.data['default_answer'] = -1
    u.data['answers'] = [4, 2, *answers]
    invoke(u, 'we_city_services', PARENT)
    assert not u.data['answers'], u.data['selections'][-4:]

w(u, s+1272, 4)  # Ordinary prisoner rolls off; named wandering captains still enter jail.
money = r(u, CASH[0])
for outcome in (1, 2):
    finish(0, outcome)
    assert not r(u, s+1316) and not r(u, s+428) and r(u, CASH[0]) == money
for i in range(8):
    finish(i, 3)
assert r(u, s+1316) == 255 and r(u, s+464) == 255 and not r(u, s+460)
money = r(u, CASH[0])
finish(7, 3)
assert r(u, CASH[0]) == money
shift(u, 120)
invoke(u, 'we_test_progress')
assert all(r(u, s+428+4*i) == prison for i in range(8))
assert save(u, 0)
personnel(0, 0, 0)  # Defer.
assert r(u, s+1316) == 255
personnel(4, 0, 3, 3, 1, 1)  # Last captive on page 3.
deadline = r(u, HOURS)//24 + 90
assert r(u, s+1316) == 127 and r(u, s+456) == deadline
assert r(u, CASH[0]) == money and not r(u, s+460)
assert save(u, 1)
load(u, 0)
assert r(u, s+1316) == 255 and r(u, s+456) == prison
load(u, 1)
assert r(u, s+1316) == 127 and r(u, s+456) == deadline
shift(u, 5)
u.mem_write(s+2372, bytes([2, 42]))
personnel(4, 3, 0)  # Cancel all.
assert r(u, s+1316) == 127 and r(u, s+2372)
personnel(4, 2, 1)  # Release ordinary only.
assert r(u, s+1316) == 127 and not r(u, s+2372)
personnel(4, 1, 1)  # Everyone remaining.
assert not r(u, s+1316) and r(u, CASH[0]) == money and not r(u, s+460)
assert all(r(u, s+428+4*i) == deadline+5 for i in range(7))
assert r(u, s+456) == deadline
print('PASS roaming defeat/withdrawal, victory, jail across saves, individual and bulk release, independent deadlines')
