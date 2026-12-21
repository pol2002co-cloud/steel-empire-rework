"""Native v0.36 prestige tactics: commands, impact math, storage and HUD.
The actor and keyboard fixtures never open a game process or mutate disk saves.
"""
from test_officer_legacy import *
from test_command_ui import HANGUL, LATIN, PITCH
from pathlib import Path
import sys

FIRST,SECOND,THIRD=SRC,SRC+0x10000,SRC+0x11000
GUN=SRC+0x12000
SURFACE,KEYS,MOUSE=0x11c0000,0x11c1000,0x11c2000
BITS=0x1170000
S=state(u)
MARK=0x40000000
EQUIPPED=0x400000
BATTLE=S+SAVE_BYTES+28
# Bypass the missing death animation object only.
u.hook_add(UC_HOOK_CODE,lambda u,p,n,d:ret(u,4),begin=0x43dd40,end=0x43dd40)

def begin(action,trait):
    invoke(u,'we_lg_reset')
    w(u,0x48d380,10)
    w(u,0x487f3c,KEYS)
    w(u,0x487738,MOUSE)
    w(u,BATTLE,0)
    w(u,S+996,0)
    for off,val in ((0x14,SURFACE),(0x200,SRC),(0x204,DEST),(0x1f0,0),(0x1d8,0),(0x1e0,1),
                    (0x228,SRC),(0x22c,SECOND),(0x230,THIRD),(0x36c,DEST),(0x370,NEAR),(0x374,FAR)):
        w(u,B+off,val)
    w(u,P+0x80,MARK|EQUIPPED|(action<<16)|(trait<<19))
    w(u,FOE+0x18,0)
    for i,a in enumerate([SRC,SECOND,THIRD,DEST,NEAR,FAR]):
        u.mem_write(a,bytes(0x300))
        actor(a,0x46320c,A if i<3 else FOE,80+i*70)
        w(u,a+0x24,145)
        w(u,a+0x98,6)
    w(u,PKT+0x30,SRC)

def tank(a,k):
    child=GUN+k*0x400
    u.mem_write(child,bytes(0x300))
    w(u,child,0x463250)
    w(u,child+0x98,10)
    w(u,a,0x463268)
    w(u,a+0xf8,child)
    return child

def tick(auto=0):
    invoke(u,'we_lg_tick',B,auto)

def key(s):
    w(u,KEYS+0x404+4*ord(s),1)
    tick()

def use():
    key('T')
    assert not r(u,B+0x1f0)
    key('T')
    assert r(u,B+0x1f0)==1

def round2():
    w(u,B+0x1e0,2)
    w(u,B+0x1f0,0)
    tick()

def harm(a):
    w(u,PKT+0x30,DEST)
    hit(a)

# Empty choices in an old save, direct editing through the forum, and
# two identical job records retain independent selection bits.
m=ready(heroes=0,generics=2)
w(m,PARENT+0x50,tp(1))
for unit in m.exp_generics:
    w(m,unit+0x38,3)
    w(m,unit+0x80,MARK|9)
m.data['default_answer']=-1
m.data['answers']=[3,0,1,0,1,0,2,1,3]
assert invoke(m,'we_city_services',PARENT)
assert not m.data['answers'],m.data['answers']
assert r(m,m.exp_generics[0]+0x80)==(MARK|EQUIPPED|9|(1<<16)|(2<<19)),m.data['selections'][-5:]
assert r(m,m.exp_generics[1]+0x80)==MARK|9
person(u,candidate,2,1,2,99,40)
foreign=0x08120085
w(u,candidate+0x80,foreign)
assert invoke(u,'we_legacy_apply',candidate,3)
assert r(u,candidate+0x80)==MARK|foreign
w(m,m.exp_generics[1]+0x80,MARK|foreign)
m.data['answers']=[3,0,1,1]
assert invoke(m,'we_city_services',PARENT)
assert not m.data['answers'] and r(m,m.exp_generics[1]+0x80)==MARK|foreign
# Actual first transfer, cancel in the picker, then choose a suggested pair.
m.mem_map(CM,0x60000)
m.mem_write(CM,bytes(u.mem_read(CM,0x60000)))
w(m,0x4880e8,CM)
generic=m.exp_generics[1]
w(m,generic+0x80,9);w(m,generic+0x48,99)
m.data['answers']=[3,0,0,0,0,2,0,4]
assert invoke(m,'we_city_services',PARENT)
assert not m.data['answers'] and r(m,generic+0x48)==1 and r(m,generic+0x80)==MARK|9
m.data['answers']=[3,0,1,1,0]
assert invoke(m,'we_city_services',PARENT)
assert not m.data['answers'] and r(m,generic+0x80)==(MARK|EQUIPPED|9|(2<<16)|(2<<19))
for action in range(1,7):
    for trait in range(1,7):
        p=ROWS+255*0x4e4
        old=MARK|EQUIPPED|0x08000085|(action<<16)|(trait<<19)
        w(u,p+8,3)
        w(u,p+0x80,old)
        w(u,p+0x48,99)
        assert invoke(u,'we_legacy_apply',p,2)
        assert r(u,p+0x80)==old
        assert cdecl(0x415c90,p,rec)==rec and cdecl(0x415db0,rec,restored)==restored
        assert r(u,restored+0x80)==old
print('PASS forum skill selection and 36 person-specific native save round trips')

# Mark chooses the maximum HP enemy. Replay from a single source doesn't
# fill another slot. Three real hits sum to 180, capped at 60 extra.
begin(1,1)
key('T');key('X');key('T')
assert not r(u,B+0x1f0)
key('T');assert r(u,B+0x1f0)
for a in (SRC,SRC,SECOND,THIRD):
    w(u,PKT+0x30,a);hit(DEST)
assert r(u,DEST+0x54)==700,r(u,DEST+0x54)
round2()
key('T');key('T')
assert not r(u,B+0x1f0)
begin(1,1)
w(u,BATTLE,1);w(u,S+340,4)
tick(1)
assert r(u,B+0x1f0)==1
for a in (SRC,SECOND,THIRD):
    w(u,PKT+0x30,a);hit(DEST)
assert r(u,DEST+0x54)==800,r(u,DEST+0x54)
w(u,BATTLE,0)
print('PASS mark participants, boss cap, cancel, F5, no recharge on round transition')

begin(2,2)
w(u,SRC+0x54,42)
w(u,SRC+0x3c,2)
tick(1);assert not r(u,B+0x1f0) # native emergency heal priority
w(u,SRC+0x3c,0)
tick(1);assert r(u,B+0x1f0)
harm(SRC)
assert (r(u,SRC+0x54),r(u,SECOND+0x54))==(12,970)
harm(SRC)
assert (r(u,SRC+0x54),r(u,SECOND+0x54))==(1,940)
harm(SRC)
assert not r(u,SRC+0x138)
begin(3,3)
w(u,BATTLE,1)
w(u,B+0x374,0)
w(u,DEST+0x154,50);w(u,NEAR+0x154,45)
tick(1)
assert (r(u,DEST+0x154),r(u,NEAR+0x154))==(40,15)
w(u,B+0x374,FAR);w(u,FAR+0x154,38)
round2();tick()
assert r(u,FAR+0x154)==18
begin(4,4)
guns=[tank(a,k) for k,a in enumerate([SRC,SECOND,THIRD])]
tick(1)
assert all(r(u,g+0x154)==50 for g in guns)
harm(SRC)
assert r(u,SRC+0x54)==1000
harm(SRC)
assert r(u,SRC+0x54)==940
# A delayed vehicle must not treat its tagged pre-zero timer as ready.
begin(3,3)
gun=tank(DEST,0)
w(u,NEAR+0x98,20);w(u,FAR+0x98,20)
use()
assert r(u,gun+0x154)==0x8000001e
for expected in range(29,-1,-1):
    w(u,0x13ef000,STOP)
    u.reg_write(UC_X86_REG_ESP,0x13ef000)
    u.reg_write(UC_X86_REG_ESI,gun)
    u.emu_start(0x43efd8,0x43f035,count=80)
    assert u.reg_read(UC_X86_REG_EIP)==0x43f035
    assert r(u,gun+0x154)==(0x80000000+expected if expected else 0)
print('PASS protection before native death, emergency heal, timing, reserves, first-hit armor')

begin(5,5)
for a in (SRC,SECOND,THIRD):w(u,a+0x64,15)
tick(1)
assert r(u,SRC+0x64)==60
harm(SRC);assert r(u,SRC+0x64)==60
w(u,SRC+0x54,20)
harm(SRC)
assert r(u,SECOND+0x64)==80
round2()
harm(SECOND);assert r(u,SECOND+0x64)==79
begin(6,6)
w(u,SRC+0x15c,restored)
w(u,restored+0x38,14)
w(u,restored+0xb4,83)
w(u,FOE+0x18,2)
key('T');key('T');assert not r(u,B+0x1f0)
w(u,FOE+0x18,0)
use();w(u,DEST+0x154,39);hit(DEST)
assert (r(u,DEST+0x54),r(u,DEST+0x154))==(910,19)
hit(DEST);assert r(u,DEST+0x54)==850
harm(SRC);harm(SRC)
assert r(u,SRC+0x54)==904
print('PASS morale floor and duration, first loss, samurai gates, delayed slash and single parry')

# Check true miss->different shooter, forcing only the native random source.
begin(1,1)
u.lg_accuracy_roll=98
tick()
hit(DEST);hit(DEST)
assert r(u,DEST+0x54)==1000
w(u,PKT+0x30,SECOND);hit(DEST)
assert r(u,DEST+0x54)==940
hit(DEST)
assert r(u,DEST+0x54)==940
u.lg_accuracy_roll=0
print('PASS observation allows a different attacker to hit once')

# Real stock font buffer and clipped native HUD drawing.
fonts=next(x for x in pe.DIRECTORY_ENTRY_RESOURCE.entries if str(x.name)=="FONTS")
for code,addr in [(128,HANGUL),(127,LATIN)]:
    f=next(x for x in fonts.directory.entries if x.id==code).directory.entries[0].data.struct
    u.mem_write(addr,bytes(pe.get_data(f.OffsetToData,f.Size)[8:]))
for off,val in ((0,1),(4,1),(12,2),(16,1),(20,HANGUL),(24,LATIN),
                (28,12),(32,12),(36,6),(40,12),(0x34,PITCH),
                (0x40,639),(0x44,479),(0x50,BITS),(0x5c,639),(0x60,479),
                (0x64,640),(0x68,480),(0x6c,PITCH)):
    w(u,SURFACE+off,val)
def render():
    u.mem_write(BITS,b'\x5b'*(PITCH*480))
    invoke(u,'we_lg_draw',B,SURFACE)
    pixels=bytes(u.mem_read(BITS,PITCH*480))
    assert all(pixels[row*PITCH+640:(row+1)*PITCH]==b'\x5b'*(PITCH-640) for row in range(480))
    return pixels
begin(2,2)
w(u,MOUSE+4,1);w(u,MOUSE+0x18,30);w(u,MOUSE+0x1c,13);w(u,MOUSE+0x2c,2)
tick();tick();assert not r(u,B+0x1f0)
preview=render()
w(u,MOUSE+0x2c,0);tick();w(u,MOUSE+0x2c,2);tick()
assert r(u,B+0x1f0)
w(u,MOUSE+0x2c,0)
begin(1,2)
w(u,P+0x80,3)
order(0)
assert render()==b'\x5b'*(PITCH*480)
w(u,P+0x80,MARK|3)
effects=[]
for i in range(5):
    order(i)
    effects.append(render())
assert len(set(effects))==5
if '--preview' in sys.argv:
    from PIL import Image
    dest=Path(sys.argv[sys.argv.index('--preview')+1])
    dest.mkdir(parents=True,exist_ok=True)
    for i,pixels in enumerate([preview,*effects]):
        img=Image.frombytes('P',(PITCH,480),pixels).crop((0,0,640,210))
        img.putpalette((ROOT/'extracted/Data.pak/steel.pal').read_bytes()[:768])
        img.save(dest/f'prestige-{i}.png')
print('PASS mouse preview and confirmation, five distinct prestige effects, ordinary control, framebuffer clipping')

