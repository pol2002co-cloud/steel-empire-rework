"""Exercise the SKIP key on the built game. No generated win/loss events."""
from test_patch import *
from battle_speed_patch import SKIP

B, A, E, ARMY, VT, CHIEF = [0x1010000 + n*0x10000 for n in range(6)]
KEY, STOP, SP, SPEED = 0x511110, 0x5ff000, 0x13f0000, 0x48ed68


class Board:
    def __init__(self, mask=0, phase=0, hp=100, used=0, enemies=1, native=False):
        self.u = u = setup()
        u.mem_map(0, 4096)  # SEH head for the native board event handler.
        self.skills, self.ticks, self.key = [], 0, 0x74
        for addr, value in ((0x48d380, 30), (0x460194, KEY), (B, VT),
                            (VT+16, 0x43ccf0), (B+0x1d8, phase), (B+0x1d4, 1),
                            (B+0x200, A), (B+0x204, E), (B+0x4c, ARMY),
                            (ARMY, 1), (ARMY+0x34, CHIEF), (B+0x1f0, used),
                            (A+0x3c, mask), (B+0x228, A), (A+0x54, hp),
                            (A+0x58, 100), (A+0x138, 1), (E+0x138, 1),
                            (B+0x36c, E), (B+0x36c+320, E+0x500),
                            (E+0x500+0x138, int(enemies>1))):
            w(u, addr, value)

        def on(pc, fn):
            u.hook_add(UC_HOOK_CODE, lambda u, pc, n, d: fn(), begin=pc, end=pc)

        def key():
            vk = r(u, u.reg_read(UC_X86_REG_ESP)+4)
            u.reg_write(UC_X86_REG_EAX, 0x8000 if vk == self.key else 0)
            ret(u, 4)

        def skill():
            assert u.reg_read(UC_X86_REG_ECX) == B and r(u, B+0x1f0) == 1
            self.skills.append(r(u, u.reg_read(UC_X86_REG_ESP)+4))
            ret(u, 4)

        def tick():
            self.ticks += 1
            ret(u)

        # Exercise the real transition into execution, substituting only
        # sprite/actor callbacks, controller, sound and UI boundaries.
        on(KEY, key)
        if native:
            w(u,A,0x46320c)
            w(u,A+4,B)
            w(u,A+8,ARMY)
            w(u,CHIEF+0x48,20)
            on(0x45046d, lambda: (u.reg_write(UC_X86_REG_EAX,1),ret(u)))
            on(0x450452, lambda: (u.reg_write(UC_X86_REG_EAX,0x1200000),ret(u)))
        else:
            on(0x43be70, skill)
        on(0x43bd40, lambda: (u.reg_write(UC_X86_REG_EAX,1),ret(u)))
        on(0x43a560, lambda: (u.reg_write(UC_X86_REG_EAX,1),ret(u)))
        on(0x43bcc0, lambda: ret(u))
        on(0x4428b0, lambda: ret(u, 4))
        on(0x439b50, tick)
        on(0x43c595, lambda: u.reg_write(UC_X86_REG_EIP, 0x43c5d8))
        on(0x43c7ae, lambda: u.reg_write(UC_X86_REG_EIP, 0x43c99e))
        for pc in (0x414020, 0x413bf0, 0x43ba80, 0x43b9f0):
            on(pc, lambda: ret(u))

    def frame(self):
        u = self.u
        w(u, SP, STOP)
        u.reg_write(UC_X86_REG_ESP, SP)
        u.reg_write(UC_X86_REG_ECX, B)
        u.emu_start(0x43c470, STOP, count=1200000)
        assert u.reg_read(UC_X86_REG_EIP) == STOP and u.reg_read(UC_X86_REG_ESP) == SP+4


for mask, hp, enemies, expected in [(0,100,1,[]), (31,50,2,[1]), (31,60,2,[3]),
                                     (31,100,1,[2]), (1,90,1,[0]), (16,100,1,[4]),
                                     (2,70,1,[1]), (8,60,1,[3]), (32,100,1,[])]:
    b = Board(mask, hp=hp, enemies=enemies)
    b.frame()
    assert b.skills == expected and b.ticks == SKIP, (b.skills,b.ticks)
    assert r(b.u,B+0x1d8) == 4 and r(b.u,B+0x1dc) == SKIP and r(b.u,B+0x1d4) == 0
    assert [r(b.u,a+0x138) for a in (A,E)] == [1,1]

for phase in range(4):
    b = Board(4, phase=phase, used=1)
    b.frame()
    assert b.skills == [] and b.ticks == SKIP
    for vk, n in ((0x73,10),(0x72,6),(0x71,1)):
        before, b.key = b.ticks, vk
        b.frame()
        assert b.ticks-before == n and not b.skills

b = Board(4)
w(b.u,0x4880e0,1)
b.frame()
assert not b.skills and b.ticks == 1
w(b.u,0x4880e0,0)
b.frame()
assert b.skills == [2]
b.u.reg_write(UC_X86_REG_ESI,B)
b.u.reg_write(UC_X86_REG_EBP,0)
b.u.emu_start(0x439456,0x43945c,count=20)
assert r(b.u,SPEED) == 1

# Real native recovery and infantry handler. The fixed RNG above yields +11.
b = Board(31,hp=38,native=True)
b.frame()
assert r(b.u,A+0x54)==49 and r(b.u,B+0x1f0)==1

# The boundary ends the frame. SKIP persists without a held key, so the next
# frame chooses exactly one skill and submits the new round.
b = Board(1,phase=4)
w(b.u,B+0x1dc,600)
b.frame()
assert b.ticks==1 and r(b.u,B+0x1d8)==0 and r(b.u,B+0x1d4)==0
b.key=0
b.frame()
assert b.skills==[0] and b.ticks==SKIP+1
for phase in (5,6,7):
    b=Board(1,phase=phase)
    b.frame()
    assert not b.skills and b.ticks==1
    assert r(b.u,B+0x1d8)==(5 if phase==6 else phase)
print("PASS F5 SKIP, native execution transition, all learned commands, healing, menu takeover, modal guard, manual cancel and battle reset")
