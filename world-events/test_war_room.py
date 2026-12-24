"""Drive the F8 command board and the bottom bar brief in the built game."""
import argparse
from struct import pack
from pathlib import Path
from PIL import Image
from test_expedition_native import *
from test_command_ui import window, call, PITCH

SURF, KEYBOARD, EVENT = 0x1800000, 0x1802000, 0x1803000
HANGUL, LATIN, BITS = 0x1810000, 0x1880000, 0x1900000
MODAL, STOP_AT, SP = 0x413240, 0x5ff000, 0x13e0000
PANEL, BAR, CELL, MINI = 0x1804000, 0x1804400, 0x1806000, 0x1805000
PATTERN = bytes([94])*PITCH*480
SLOT = 1260  # Harbor.slot, right after its Exchange
TOWN, WORLD = 0x462738, 0x461954
TODO, HELP = 0x48, 0x48+64*3+4  # WarRoom offsets

u = ready()
s = state(u)
fleet = s+7256
u.mem_map(SURF, 0x180000)
fonts = next(x for x in pe.DIRECTORY_ENTRY_RESOURCE.entries if str(x.name) == "FONTS")
for code, addr in ((128, HANGUL), (127, LATIN)):
    rec = next(x for x in fonts.directory.entries if x.id == code).directory.entries[0].data.struct
    u.mem_write(addr, bytes(pe.get_data(rec.OffsetToData, rec.Size)[8:]))
w(u, 0x487738, EVENT-24)
w(u, 0x487f3c, KEYBOARD)
fail = [False]


def surface(sf):
    for off, ptr in ((20, HANGUL), (24, LATIN), (0x50, BITS)):
        w(u, sf+off, ptr)


def border(u, pc, size, data):
    if pc == 0x413080:
        d = u.reg_read(UC_X86_REG_ECX)
        if fail[0]:
            w(u, d+0x14, 0)
        else:
            window(u, d, PARENT, (8, 8, 463, 121), SURF, SURF+700)
            surface(SURF)
        ret(u, 12)
    else:
        ret(u)


for pc in (0x412f40, 0x413080, 0x412fe0, 0x403a70, 0x403a90):
    u.hook_add(UC_HOOK_CODE, border, begin=pc, end=pc)


def parent(kind):
    window(u, PARENT, 0, (0, 0, 640, 480), SURF+256, SURF+520)
    w(u, PARENT, kind)
    w(u, PARENT+0x38, 0x13a6000 if kind == WORLD else 0)
    w(u, PARENT+0x50, tp(1))


def run_to(address):
    u.emu_start(address, STOP_AT, count=12000000)
    return u.reg_read(UC_X86_REG_EIP)


u.hook_add(UC_HOOK_CODE, lambda u, *a: u.emu_stop(), begin=MODAL, end=MODAL)


def press():
    """F8 from the map or a town. Returns the open dialog, or 0."""
    u.data.update(answers=[], default_answer=-1, selections=[], texts=[])
    w(u, SP, STOP_AT)
    w(u, SP+4, PARENT)
    u.reg_write(UC_X86_REG_ESP, SP)
    at = run_to(int(EX['we_war_room'], 16))
    if at == STOP_AT:
        assert u.reg_read(UC_X86_REG_ESP) == SP+8
        return 0
    assert at == MODAL
    d = u.reg_read(UC_X86_REG_ECX)
    w(u, d+0x28, 1)
    press.frame = u.context_save()
    return d


def finish(d, answer):
    """Return from the modal pump and follow the shortcut to its next stop."""
    assert (r(u, d+0x28), r(u, d+0x2c)) == (0, answer), (values(u, d+0x28, 2), answer)
    u.context_restore(press.frame)
    u.reg_write(UC_X86_REG_EAX, answer)
    ret(u)
    at = run_to(u.reg_read(UC_X86_REG_EIP))
    if at == MODAL:
        other = u.reg_read(UC_X86_REG_ECX)
        w(u, G+82*4, r(u, G+82*4) & ~AUTO)
        return 'window', values(u, other, 1)[0]
    assert at == STOP_AT and u.reg_read(UC_X86_REG_ESP) == SP+8
    return 'done', u.reg_read(UC_X86_REG_EAX)


def key(d, code):
    w(u, KEYBOARD+0x404+4*code, 1)
    call(u, r(u, r(u, d)+8), this=d)
    assert not r(u, KEYBOARD+0x404+4*code)


def point(d, x, y, flags):
    for off, v in ((0, x), (4, y), (0x14, flags)):
        w(u, EVENT+off, v)
    call(u, r(u, r(u, d)+12), EVENT, this=d)


def said():
    return str(u.data['selections'])+str(u.data['texts'])


def picture(d, path=None):
    u.mem_write(BITS, PATTERN)
    call(u, r(u, r(u, d)+4), this=d)
    data = bytes(u.mem_read(BITS, len(PATTERN)))
    assert data != PATTERN
    for y in range(480):
        a, b = (8, 632) if 8 <= y < 472 else (0, 0)
        row = y*PITCH
        assert data[row:row+a] == PATTERN[row:row+a] and data[row+b:row+PITCH] == PATTERN[row+b:row+PITCH]
    save(data, path)


def save(data, path):
    if not path:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.frombytes('P', (PITCH, 480), data).crop((0, 0, 640, 480))
    img.putpalette((ROOT/'extracted/Data.pak/steel.pal').read_bytes()[:768])
    img.save(path)


args = argparse.ArgumentParser()
args.add_argument('--preview', type=Path)
out = args.parse_args().preview
shot = (lambda n: out/(n+'.png')) if out else (lambda n: None)

parent(TOWN)
before_flag = r(u, G+82*4)
AUTO = 0x80000000
globals_before = bytes(u.mem_read(G, 400))
save_before = bytes(u.mem_read(s, SAVE_BYTES))
d = press()
assert d, 'F8 opens the board'
assert r(u, G+82*4) == before_flag | AUTO, 'board holds the busy flag'
TABLE = r(u, d)
picture(d, shot('board-town'))
key(d, 27)
assert finish(d, 1) == ('done', 1)
assert bytes(u.mem_read(s, SAVE_BYTES)) == save_before
assert bytes(u.mem_read(G, 400)) == globals_before

# Shortcut -> evidence that the existing screen was reached.
ROUTES = {'5': '긴급 방어를 요청한 도시가 없습니다', '7': '훈련 예상', '8': '포룸 인사 안내', '9': '정비창 기체 강화',
          'Q': '닫기 / 의뢰', 'W': '파견 보내기', '3': '선박 위치는 월드맵에서', 'S': '타 세력 주둔 도시',
          }
KEYS = '123456789QWEASDFGH'
for letter, text in ROUTES.items():
    d = press()
    key(d, ord(letter))
    assert finish(d, 5+KEYS.index(letter)) == ('done', 1), letter
    assert text in said(), (letter, said())
for letter in '124':
    d = press()
    key(d, ord(letter))
    kind, table = finish(d, 5+KEYS.index(letter))
    assert kind == 'window' and table != TABLE, letter
for letter in '6ADF':
    d = press()
    key(d, ord(letter))
    assert finish(d, 5+KEYS.index(letter))[0] == 'done' and len(said()) > 8, (letter, said())
d = press()
key(d, ord('E'))
assert finish(d, 16) == ('done', 0), 'story journal keeps the native route'

# H turns the page; Esc comes back to the board, a second Esc closes it.
d = press()
key(d, ord('H'))
assert r(u, d+0x28) == 1 and r(u, d+HELP) == 1
picture(d, shot('board-help'))
key(d, ord('5'))
assert r(u, d+0x28) == 1, 'shortcuts sleep under the guide'
key(d, 27)
assert r(u, d+0x28) == 1 and r(u, d+HELP) == 0
for k in range(5, 23):  # every tile answers with its own description
    box = (18+(k-5)//3 % 2*304+(k-5) % 3*96+47, 188+(k-5)//6*110+29) if k < 17 else (12+(k-17)*101+47, 389)
    point(d, *box, 0)
    assert r(u, d+0x3c) == k, k
    picture(d, shot('board-hover') if k == 6 else None)
key(d, 27)
assert finish(d, 1) == ('done', 1)

# A press released on another button does nothing.
d = press()
point(d, 60, 215, 2)
point(d, 160, 215, 4)
assert r(u, d+0x28) == 1
point(d, 60, 215, 2)
point(d, 60, 215, 4)
assert finish(d, 5)[0] == 'window'
print('PASS board: keys, mouse, story route, native frame')

# Forum-only work from the map gives directions instead of opening.
parent(WORLD)
d = press()
picture(d, shot('board-world'))
key(d, ord('7'))
finish(d, 11)
assert '포룸 도시 화면에서' in said() and '훈련 예상' not in said()
d = press()
key(d, ord('2'))
assert finish(d, 6)[0] == 'window', 'harbor opens from the map'
# A town that refuses trade refuses its harbor too.
parent(TOWN)
w(u, PARENT+0x50, tp(28))
d = press()
key(d, ord('2'))
assert finish(d, 6)[0] == 'done' and '항만을 이용할 수 없습니다' in said()

# Urgent rows, most urgent first; row 1 answers to Enter.
for slot, state_ in ((0, 4), (1, 5)):
    u.mem_write(fleet+136*slot, pack('<10I', 1, 1, 27, r(u, HOURS)-10, r(u, HOURS)+40, state_, 100, 0, 30, 0))
w(u, s+968, 6)
w(u, s+972, r(u, HOURS)//24+5)


def todo(d):
    n = r(u, d+0x44)
    return [bytes(u.mem_read(d+TODO+64*i, 60)).split(b'\0')[0].decode('cp949') for i in range(n)]


parent(TOWN)
d = press()
rows = todo(d)
assert '긴급 방어 / 5일' in rows[0] and '1호선 해적 출현' in rows[1] and '2호선 폭풍' in rows[2], rows
picture(d, shot('board-urgent'))
key(d, 13)
assert finish(d, 2)[0] == 'done' and '긴급 방어를 요청한 도시가 없습니다' not in said(), 'Enter answers the deadline first'
d = press()
point(d, 300, 130, 2)
point(d, 300, 130, 4)
assert finish(d, 4)[0] == 'window'
harbor = r(u, u.reg_read(UC_X86_REG_ECX)+0x3c)
assert r(u, harbor+SLOT) == 1, 'the second ship opens its own page'

# Two loaded legions at Forum: each row opens the exchange on its own legion.
u.mem_write(fleet, bytes(272))
w(u, s+968, 0)
no_armies(u)
for no, good in ((1, 10), (4, 12)):
    station(u, army(no), 1)
    hold = s+3456+(no-1)*100
    w(u, hold, r(u, r(u, army(no)+0x34)))
    u.mem_write(hold+4+4*good, pack('<HBB', 450, 5, 8))
d = press()
rows = todo(d)
assert '제1군단 화물 도착' in rows[0] and '제4군단 화물 도착' in rows[1], rows
point(d, 300, 100, 2)
point(d, 300, 100, 4)
assert finish(d, 3)[0] == 'window'
trade = r(u, u.reg_read(UC_X86_REG_ECX)+0x3c)
assert [r(u, trade+i) for i in (4, 16, 20, 24, 28)] == [tp(1), 4, 12, 5, 0]

# Story dialogue and a failed window both fall back to the old notebook.
w(u, G+19*4, 1)
assert press() == 0 and '본편 사건 /' in said()
w(u, G+19*4, 0)
fail[0] = True
assert press() == 0 and '본편 사건 /' in said()
fail[0] = False
print('PASS board: map, Forum guidance, urgent order, Enter, fallbacks')

# Bottom bar: only the empty cell carries the brief.
window(u, PANEL, 0, (0, 357, 640, 123), BAR, BAR+700)
surface(BAR)
for off, v in ((0x38, MINI), (0x3c, CELL)):
    w(u, PANEL+off, v)
for off, v in ((0, 0x460a6c), (0x28, r(u, 0x48c3d8)), (4, 10), (8, 370)):
    w(u, MINI+off, v)
if not r(u, 0x476fe8):
    w(u, 0x476fe8, 1)


def bar():
    u.mem_write(BITS, PATTERN)
    call(u, int(EX['we_route_map'], 16), PANEL)
    data = bytes(u.mem_read(BITS, len(PATTERN)))
    hits = [(i % PITCH, i//PITCH) for i, v in enumerate(data) if v != 94]
    return data, [p for p in hits if p[0] >= 130]


w(u, CELL+0x28, 0)
before = bytes(u.mem_read(s, SAVE_BYTES))
data, ink = bar()
assert ink and all(212 <= x < 498 and 384 <= y < 467 for x, y in ink), (min(ink), max(ink))
assert bytes(u.mem_read(s, SAVE_BYTES)) == before
save(data, shot('bar'))
w(u, CELL+0x28, 1)
assert not bar()[1], 'native army or town details win'
w(u, CELL+0x28, 0)
w(u, G+19*4, 1)
assert not bar()[1]
print('PASS bottom bar: brief bounds, native details, dialogue, read-only state')
