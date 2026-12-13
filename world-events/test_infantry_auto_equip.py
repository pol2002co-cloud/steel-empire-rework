"""Run the actual equipment-window bind and native equip routine."""
from test_patch import entries, r, ret, setup, w, UC_HOOK_CODE
from test_patch import UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP, ROOT

SITE, STOP = 0x42db56, 0x42db5b
ARMY, WINDOW, PEOPLE = 0x1000000, 0x1010000, 0x1020000
STACK = 0x13f0000
ITEM_SIZE = 0x10c
archive = (ROOT / 'package/patch104.pak').read_bytes()
offset = next(o for name, _, o, _, _ in entries(archive) if name == 'item.dat')


def item(uc, ptr, ident):
    stock = offset+4+(ident-1)*288
    uc.mem_write(ptr,ident.to_bytes(4,'little')+archive[stock:stock+ITEM_SIZE-4])


def fixture(army_type=0, owner=1, legion=2):
    uc=setup()
    w(uc,ARMY,owner);w(uc,ARMY+0x14,legion);w(uc,ARMY+0x18,army_type)
    for i,job in enumerate((5,3,7,4,3,3)):
        p=PEOPLE+i*0x800
        w(uc,ARMY+0x60+i*4,p)
        w(uc,p+0x44,1<<job);w(uc,p+0x54,100);w(uc,p+0x58,100)
    return uc


def bag(slot):
    return ARMY+0x1a4+slot*ITEM_SIZE


def worn(person,slot):
    return PEOPLE+person*0x800+0xb4+slot*ITEM_SIZE


def open_inventory(uc,army=ARMY):
    w(uc,STACK,army)
    uc.reg_write(UC_X86_REG_ESP,STACK)
    uc.reg_write(UC_X86_REG_ECX,WINDOW)
    uc.emu_start(SITE,STOP,count=500000)
    assert uc.reg_read(UC_X86_REG_EIP)==STOP and uc.reg_read(UC_X86_REG_ESP)==STACK+4
    assert r(uc,WINDOW+0x44)==army and r(uc,WINDOW+0x48)==(army+0x1a4 if army else 0)


u=fixture()
for slot,ident in enumerate((1,44,34,54,56,53,62,41,55)):
    item(u,bag(slot),ident)
item(u,worn(1,2),58)
item(u,worn(3,0),7)
item(u,worn(3,1),53)
w(u,PEOPLE+4*0x800+4,1)
w(u,PEOPLE+5*0x800+0x54,0)
open_inventory(u)
assert [r(u,worn(i,0)) for i in range(6)]==[44,1,34,7,0,0]
assert [r(u,worn(i,1)) for i in range(6)]==[54,0,56,53,0,0]
assert [r(u,worn(0,slot)) for slot in (1,2,3)]==[54,0,0]
assert r(u,worn(1,2))==58 and r(u,worn(1,1))==0 and r(u,worn(3,2))==55
assert [r(u,bag(i)) for i in range(9)]==[0,0,0,0,0,53,62,41,0]
assert bytes(u.mem_read(worn(0,0),ITEM_SIZE))==bytes([44])+bytes(u.mem_read(bag(1)+1,ITEM_SIZE-1))
before=bytes(u.mem_read(ARMY,0x5600)),bytes(u.mem_read(PEOPLE,0x3000))
open_inventory(u)
assert before==(bytes(u.mem_read(ARMY,0x5600)),bytes(u.mem_read(PEOPLE,0x3000)))

# Preserve existing medal and consumable slots, then continue to later troops
# in rounds, starting with troops who have the fewest accessories.
u=fixture()
item(u,worn(0,1),53)
item(u,worn(0,3),58)
for i in range(5):
    item(u,bag(i),54)
open_inventory(u)
assert [[r(u,worn(person,slot)) for slot in (1,2,3)] for person in (0,1,2)]==[
    [53,0,58],[54,0,0],[54,0,0]]
assert all(not r(u,bag(i)) for i in range(5))

for kind,owner,legion in ((1,1,1),(2,1,1),(3,1,1),(0,12,1),(0,1,10),(0,1,0)):
    u=fixture(kind,owner,legion);item(u,bag(0),1);item(u,bag(1),54)
    open_inventory(u)
    assert [r(u,bag(i)) for i in range(2)]==[1,54]
    assert not r(u,worn(0,0)) and not r(u,worn(0,1))
u=fixture();open_inventory(u,0)
u=fixture()
item(u,bag(0),1)
u.hook_add(UC_HOOK_CODE,lambda uc,pc,n,d:ret(uc),begin=0x426580,end=0x426580)
w(u,STACK,ARMY)
u.reg_write(UC_X86_REG_ESP,STACK)
u.reg_write(UC_X86_REG_ECX,WINDOW)
u.emu_start(0x41c2c9,0x41c2ce,count=500000)
assert u.reg_read(UC_X86_REG_EIP)==0x41c2ce and u.reg_read(UC_X86_REG_ESP)==STACK+4
assert r(u,WINDOW+0x40)==ARMY and r(u,worn(0,0))==1 and r(u,bag(0))==0
print('PASS native inventory auto-equip: legal slots, restricted weapons, protected stock and repeated opens')

for site in (0x4188d4, 0x427c3f, 0x429559):
    u=fixture()
    item(u,bag(0),1)
    item(u,bag(79),54)
    for _ in range(2):
        w(u,STACK,ARMY)
        u.reg_write(UC_X86_REG_ESP,STACK)
        u.reg_write(UC_X86_REG_ECX,WINDOW)
        u.emu_start(site,site+5,count=500000)
        assert r(u,WINDOW+0x44)==ARMY and u.reg_read(UC_X86_REG_ESP)==STACK+4
        assert r(u,worn(0,0))==1 and r(u,worn(0,1))==54
        assert not r(u,bag(0)) and not r(u,bag(79)) and not r(u,worn(0,2))
print('PASS inventory opening and army switching: three additional live bind calls')

u=fixture()
for i in range(18):item(u,bag(i),54)
open_inventory(u)
assert all(r(u,worn(i,k))==54 for i in range(6) for k in (1,2,3))
assert all(not r(u,bag(i)) for i in range(18))
print('PASS full accessory distribution')

u=fixture()
for i in (6,7):
    p=PEOPLE+i*0x800
    w(u,ARMY+0x34+4*(i-6),p)
    w(u,p+0x44,8);w(u,p+0x54,100)
for i in range(8):item(u,bag(i),54)
open_inventory(u)
assert all(r(u,worn(i,1))==54 and not r(u,worn(i,2)) for i in range(8))
print("PASS detached leaders and fair first round")

u=fixture()
w(u,PEOPLE,20);w(u,PEOPLE+0x38,14);w(u,PEOPLE+0x44,16384)
item(u,bag(0),1);item(u,bag(1),83);item(u,bag(2),54)
open_inventory(u)
assert r(u,worn(0,0))==83 and r(u,worn(0,1))==54
assert not r(u,bag(1)) and r(u,worn(1,0))!=83
print('PASS exclusive automatic sword assignment for a converted hero')
