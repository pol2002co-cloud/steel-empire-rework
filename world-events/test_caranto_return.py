"""Run Caranto's actual victory, troop disposal, arrival and attachment code."""
from test_imperial_campaign import *

BATTLE = 0x1190000
SLOTS = TOWN + 0x50654
START = 0x13f0000

def caranto(slot):
    u, units = imperial_fixture()
    # The reported save already has nine home armies deployed elsewhere.
    for i in range(slot-1):
        w(u, TOWN+0x118+0x55b0*i, i+1)
    seed(u)
    enemy = r(u, SLOTS + 4*(slot-1))
    assert enemy and r(u,enemy+0x14)==slot and len(units)==80
    for a,v in [(TOWN+0x10,15),(ARMY+4,DEST),(ARMY+8,0),(ARMY+0x10,ACTOR),
                (FRAME+0x50,WORLD),(BATTLE+0x48,TOWN),(BATTLE+0x4c,ARMY),
                (BATTLE+0x50,enemy),(BATTLE+0x1e8,1),(BATTLE+0x204,BATTLE+0x1000),
                (BATTLE+0x200,BATTLE+0x2000),(BATTLE+0x2138,1)]:
        w(u,a,v)
    u.messages=[]
    def boundary(u,pc,n,data):
        sp=u.reg_read(UC_X86_REG_ESP)
        if pc==0x420c50:
            w(u,r(u,sp+4)+0x10,BATTLE+0x3000)
            ret(u,8)
        elif pc==0x420b70:ret(u,4)
        elif pc==0x4500e6:ret(u)
        elif pc==0x442a20:
            u.messages.append(r(u,sp+4))
            ret(u,12)
        elif pc==0x450452:
            u.reg_write(UC_X86_REG_EAX,0x12d0000)
            ret(u)
        elif pc==0x4393a0:u.emu_stop()
    u.hook_add(UC_HOOK_CODE,boundary)
    return u,enemy

def win(u,enemy):
    u.reg_write(UC_X86_REG_EBP,BATTLE)
    u.reg_write(UC_X86_REG_EDI,0)
    u.emu_start(0x439828,0x439962,count=150000)
    assert u.reg_read(UC_X86_REG_EIP)==0x439962
    assert not r(u,enemy+0x14) and not r(u,enemy+0x1c)
    assert not (r(u,TOWN+0x10)&1)

def arrive(u,expected=0):
    u.reg_write(UC_X86_REG_ESP,START)
    u.reg_write(UC_X86_REG_EBX,CITY)
    u.reg_write(UC_X86_REG_EDI,ACTOR)
    u.reg_write(UC_X86_REG_ESI,FRAME)
    u.emu_start(0x41b28f,0x41b61f,count=50000)
    pc=u.reg_read(UC_X86_REG_EIP)
    if expected:
        assert pc==0x4393a0 and r(u,u.reg_read(UC_X86_REG_ESP)+8)==expected
        assert u.messages==[0x46c068]
    else:
        assert pc==0x41b61f and not u.messages, ('repeat siege',hex(pc),[hex(v) for v in u.messages])
        assert r(u,SLOTS)==ARMY and r(u,ARMY+8)==TOWN and r(u,ARMY+0x10)==0
        assert r(u,0x48d398+89*4)==32

for slot in range(1,16):
    u,enemy=caranto(slot)
    win(u,enemy)
    remaining=r(u,SLOTS+4*(slot-1))
    arrive(u)
    assert remaining==0, ('dead garrison retained',slot)
    seed(u)
    assert r(u,SLOTS)==ARMY and not (r(u,TOWN+0x10)&1)
    print('PASS win and return, slot',slot)

# A prior build can already have left a disposed army in the high slots.
u,enemy=caranto(10)
win(u,enemy)
w(u,SLOTS+36,enemy)
w(u,enemy+0x34,0)
arrive(u)
assert not r(u,SLOTS+36)
u,enemy=caranto(10)
arrive(u,enemy)
u,enemy=caranto(10)
win(u,enemy)
other=TOWN+0x104+14*0x55b0
for a,v in [(other,8),(other+8,TOWN),(other+0x14,15),(other+0x1c,3),
            (other+0x34,PERSON),(SLOTS+56,other),(SLOTS+36,enemy)]:w(u,a,v)
arrive(u,other)
assert not r(u,SLOTS+36) and r(u,SLOTS+56)==other
u,enemy=caranto(10)
w(u,SLOTS+36,other)
win(u,enemy)
assert r(u,SLOTS+36)==other, 'unrelated resident was removed'
print('PASS stale slot repair, first siege and remaining live defender')

