"""Local products and time-limited orders through the compiled city menus."""
from pathlib import Path
import re
import struct

from test_expedition_native import (CASH, G, HOURS, PARENT, army, invoke, no_armies,
                                    r, ready, state, station, tp, w)

u = ready()
s = state(u)
a = army(1)
no_armies(u)
w(u, r(u, a+0x34), 14)
w(u, G+11*4, 10)
towns = Path(__file__).with_name('extracted').joinpath('Data.pak', 'town.dat').read_bytes()
open_cities = []
for city in range(1, 63):
    country, _, flags = struct.unpack_from('<3I', towns, 4+(city-1)*516+32)
    w(u, tp(city)+8, country)
    w(u, tp(city)+16, flags)
    if city in (1, 27) or not flags & 3:
        open_cities.append(city)


def visit(city):
    station(u, a, city)
    w(u, PARENT+0x50, tp(city))


def trade(*choices):
    service = 2 if r(u, PARENT+0x50) == tp(1) else 0
    u.data.update(answers=[service, *choices], default_answer=-1, selections=[], texts=[])
    assert invoke(u, 'we_city_services', PARENT)
    assert not u.data['answers'], (choices, u.data['selections'], u.data['texts'])
    return u.data['selections'][1:]


def lot(good):
    return struct.unpack('<HBB', u.mem_read(s+3460+good*4, 4))


def on_sale():
    # Last row on page 3 plus the final page, excluding navigation buttons.
    menu, _, _, third, last = trade(0, 3, 3, 3, -1)
    special = [third[2], *last[:-2]]
    assert f'{8+len(special)}종' in menu[0] and all('[산지]' in row for row in special)
    return [row.split(' [산지]')[0] for row in special]


inventory = {}
for city in open_cities:
    visit(city)
    inventory[city] = on_sale()
    assert len(inventory[city]) == (3 if city in (25, 26, 27) else 2)
assert len({frozenset(rows) for rows in inventory.values()}) == len(inventory)
assert len(set().union(*inventory.values())) == 16
assert inventory[1] == ['포도주', '양모']
for city, name in enumerate(('설원 수정', '청강석', '공국 훈장'), 25):
    assert [k for k, rows in inventory.items() if name in rows] == [city]
    visit(city)
    w(u, G+11*4, 0)
    w(u, s+12, (city-25) << 8)
    assert not trade()
    w(u, s+12, (city-24) << 8)
    assert on_sale()[-1] == name
    w(u, G+11*4, 2)
    assert not trade()
    w(u, G+11*4, 10)
    flags = r(u, tp(city)+16)
    w(u, tp(city)+16, flags | 1)
    assert not trade()
    w(u, tp(city)+16, flags)
    w(u, s+12, 0)
print('PASS unique town inventories, duchy unlock, capital and siege guards, all 16 specialties')

# Buy the three exclusive products in the duchy. Unlisted goods can be sold
# from a carrier without being offered for purchase by the importing town.
w(u, HOURS, 60*24)
initial = r(u, CASH[0])
costs = []
for city in (25, 26, 27):
    visit(city)
    before = r(u, CASH[0])
    offers = trade(0, 3, 3, 3, 1, 1, 0, -1)[-1]
    paid = (before-r(u, CASH[0]))//100
    assert paid > 0 and lot(city-4) == (paid, 5, city)
    costs.append(paid)
assert '도시1 /' in offers[0] and '73700' in offers[0], offers
trade(3, 0, 2, 0, 1)
assert any('서훈식' in text and '10일 남음' in text and f'{(737*5-costs[2])*100:,}' in text
           for _, text in u.data['texts']), u.data['texts']
visit(1)
assert on_sale() == ['포도주', '양모']
# Forum accepts medals for a ceremony through day 69. Base rates 147%, 160%
# and 162% yield these bids only with a 35-point bonus on the first two days.
for day, expected in ((60, 73700), (69, 78900), (70, 65600)):
    w(u, HOURS, day*24)
    stock = trade(1, -1)[1]
    assert int(re.search(r'매각 ([\d,]+)', stock[2])[1].replace(',', '')) == expected, stock

before = r(u, CASH[0])
trade(1, 2, 1, 0)
assert r(u, CASH[0])-before == 5*65600 and lot(23) == (0, 0, 0)
ledger = s+4720
assert r(u, ledger) == 3
assert tuple(r(u, ledger+col+23*4) for col in (4, 100, 196)) == (5, 5*656, costs[2])
for g in (21, 22):
    trade(1, 0, 1, 0)
    assert lot(g) == (0, 0, 0)
assert not r(u, s+3456) and r(u, CASH[0]) > initial
print('PASS timed premium, actual blended cargo margin, expiry, selling imports and ledger slot 24')
