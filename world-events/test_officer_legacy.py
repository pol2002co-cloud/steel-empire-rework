"""Execute new contracts and prestige orders against the integrated x86 image."""
from test_expedition_native import *
from officer_art import NAMES, LEVELS, ACTIVE, PASSIVE
from quest_art import RAW
import hashlib

CM=0x1500000
ROWS=CM+0x1000
B=0x12a0000
A=0x12a2000
FOE=0x12a4000
P=0x12a6000
SRC=B+0x8000
DEST=SRC+0x800
NEAR=DEST+0x800
FAR=NEAR+0x800
PKT=FAR+0x800

u=ready(heroes=0,generics=0)
u.mem_map(CM,0x60000);w(u,0x4880e8,CM);w(u,CM,278);w(u,CM+4,ROWS)
pak=(ROOT/'package/patch104.pak').read_bytes()
def asset(name):
    nm,flag,pos,n,_=next(e for e in entries(pak) if e[0]==name)
    assert not flag
    return pak[pos:pos+n]
char=asset("char.dat");faces=asset("portrait.spr")
assert struct.unpack_from('<I',faces,4)==(278,)
# Execute the stock character/portrait loader. Mock its asset stream and
# allocator only; all row decoding and RLE frame lookups use the game code.
loader=setup();loader.mem_map(CM,0x60000);blob=0x1800000;loader.mem_map(blob,0x400000)
loader.mem_write(blob,faces);figure=asset('figure.spr')
loader.mem_write(blob+0x300000,figure)
stream=0x1200000;vtable=stream+0x100;reader=0x511000;w(loader,stream,vtable);w(loader,vtable+4,reader)
pos=0
def io_hook(v,pc,size,data):
    global pos
    sp=v.reg_read(UC_X86_REG_ESP);this=v.reg_read(UC_X86_REG_ECX)
    if pc==0x413cd0:
        w(v,this+4,blob if this==CM+8 else blob+0x300000);v.reg_write(UC_X86_REG_EAX,1);ret(v,4)
    elif pc==0x447c50:v.reg_write(UC_X86_REG_EAX,stream);ret(v)
    elif pc==reader:
        dst,n=r(v,sp+4),r(v,sp+8);v.mem_write(dst,char[pos:pos+n]);pos+=n;v.reg_write(UC_X86_REG_EAX,n);ret(v,8)
    elif pc==0x450452:v.reg_write(UC_X86_REG_EAX,ROWS);ret(v)
    elif pc==0x447da0:ret(v)
    elif pc==0x416290:ret(v,8)
for pc in (0x413cd0,0x447c50,reader,0x450452,0x447da0,0x416290):loader.hook_add(UC_HOOK_CODE,io_hook,begin=pc,end=pc)
loader.reg_write(UC_X86_REG_ECX,CM)
assert invoke(loader,0x414a00,0,0,0)==1 and pos==len(char)
u.mem_write(ROWS,bytes(loader.mem_read(ROWS,278*0x4e4)))
portraits=[]
for i,name_ in enumerate(NAMES):
    ident=256+i;row=ROWS+(ident-1)*0x4e4
    raw=char[4+348*(ident-1):4+348*ident]
    assert raw[8:40].split(b'\0')[0].decode('cp949')==name_
    assert struct.unpack_from('<I',raw,144)==(LEVELS[i],)
    assert struct.unpack_from('<2I',raw,180)==(ACTIVE[i],PASSIVE[i])
    frame=8+struct.unpack_from('<I',faces,8+4*(ident-1))[0]
    assert struct.unpack_from('<4I',faces,frame)==(68,72,68,72)
    for y in range(72):
        at=frame+16+4*y;pos=at+struct.unpack_from('<I',faces,at)[0];rowbytes=b''
        while faces[pos]>1:
            n=faces[pos]&63;assert faces[pos]&128;rowbytes+=faces[pos+1:pos+n+1];pos+=n+1
        assert len(rowbytes)==68 and faces[pos]==int(y==71)
    portraits.append(hashlib.sha256(faces[frame:pos]).digest())
    assert r(u,row)==ident and r(u,row+0x38)==i+1 and r(u,row+0x48)==LEVELS[i]
    assert r(u,row+0xa8)==blob+frame and r(u,row+0x50)>0
    assert r(u,row+0x7c)==ACTIVE[i] and r(u,row+0x80)&PASSIVE[i]==PASSIVE[i]
assert len(set(portraits))==13
# Commissioning is accessible through the real forum office and shows the
# authored portrait. Decline the contract and leave the menu.
w(u,PARENT+0x50,tp(1));office=0x13aa000
for off,value in ((4,tp(1)),(8,1),(12,1)):w(u,office+off,value)
u.data['answers']=[1,3,2,0,1,-1];u.data['default_answer']=-1
assert invoke(u,'we_building_services',PARENT,office)
assert not u.data['answers'] and 35 in u.data['art_scenes'] and r(u,tp(1)+0x50a50)==0
w(u,HOURS,0);state(u)
assert pump_ex(u) and (r(u,state(u)+396)&8191)==1
pump_ex(u);assert (r(u,state(u)+396)&8191)==1
w(u,HOURS,60*24)
for attempt in range(4):
    pump_ex(u)
    if (r(u,state(u)+396)&8191)==8191:break
assert (r(u,state(u)+396)&8191)==8191
w(u,HOURS,0)
assert not invoke(u,'we_officer_hire',tp(1),1)
w(u,HOURS,60*24);w(u,CASH[0],0)
assert not invoke(u,'we_officer_hire',tp(1),0)
w(u,CASH[0],1000000)
for k in range(13):
    cash=r(u,CASH[0])
    assert invoke(u,'we_officer_hire',tp(1),k)==1
    chief=r(u,r(u,MASTERS+4)+8)
    assert (r(u,chief),r(u,chief+8),name(u,chief+24))==(256+k,3,NAMES[k])
    assert not invoke(u,'we_officer_hire',tp(1),k)
    assert r(u,CASH[0])==cash-(20000+5000*k)
assert r(u,tp(1)+0x50a50)==13

def actor(a,vt,group,x=0):
    for off,v in ((0,vt),(4,B),(8,group),(0x138,1),(0x54,1000),(0x58,1000),
                  (0x64,80),(0x68,100),(0x20,x),(0x70,40),(0x78,40)):
        w(u,a+off,v)
actor(SRC,0x463268,A)
for t,x in ((DEST,100),(NEAR,130),(FAR,300)):actor(t,0x46320c,FOE,x)
for off,v in ((0x4c,A),(0x50,FOE),(0x228,SRC),(0x36c,DEST),(0x370,NEAR),(0x374,FAR)):w(u,B+off,v)
w(u,A,1);w(u,A+0x34,P);w(u,P+0x80,0x40000000)
w(u,PKT+0x30,SRC)
def order(k):invoke(u,'we_legacy_order',B,k)
def hit(t,acc=300,damage=100):
    w(u,PKT,0);w(u,PKT+8,acc)
    for off in (12,16,20,24):w(u,PKT+off,damage)
    u.reg_write(UC_X86_REG_ECX,t)
    invoke(u,r(u,r(u,t)+20),2005,PKT,0)

order(0);hit(DEST);assert r(u,DEST+0x54)==900
order(2);w(u,DEST+0x78,30000);hit(DEST,0);assert r(u,DEST+0x54)==770
order(3);w(u,DEST+0x78,0);hit(DEST);assert r(u,NEAR+0x54)==990 and r(u,FAR+0x54)==1000
w(u,SRC+0x54,21);order(1);assert r(u,SRC+0x54)==1000
order(4);assert r(u,FAR+0x64)==40
w(u,P+0x80,0);prior=r(u,FAR+0x64);order(4);assert r(u,FAR+0x64)==prior
print('PASS 13 portraits, native recruitment, cost, date, duplicate protection, native impact handlers, 5 prestige orders and ordinary commander control')


# Force only the engine's random source, leaving native hit/crit/armor math intact.
def roll(u,pc,size,data):u.reg_write(UC_X86_REG_EAX,getattr(u,'lg_accuracy_roll',0));ret(u)
u.hook_add(UC_HOOK_CODE,roll,begin=0x45046d,end=0x45046d)
def passive(mask):
    w(u,P+0x80,0x40000000|mask);order(1)
    actor(SRC,0x463268,A);actor(DEST,0x46320c,FOE,100)
    w(u,PKT+0x30,SRC)
passive(1);w(u,SRC+0x54,499);hit(DEST);assert r(u,DEST+0x54)==890
passive(2);w(u,DEST+0x78,80);hit(DEST,0);assert r(u,DEST+0x54)==940
passive(4);w(u,SRC+0x54,499);hit(DEST);assert r(u,SRC+0x54)==580
passive(8);hit(DEST);assert r(u,SRC+0x64)==100
passive(16);hit(DEST);assert r(u,DEST+0x64)==69
passive(32);w(u,SRC+0x54,499);hit(DEST);assert r(u,SRC+0x54)==620
passive(64);w(u,PKT+0x30,DEST);hit(SRC);assert r(u,SRC+0x54)==965
passive(128);hit(DEST);assert r(u,DEST+0x54)==870
# Exercise the installed native order hook rather than only calling its export.
# Roar dispatches particles and the original debuff: skip only the art callback.
vt=0x12b8000;w(u,B,vt);w(u,vt+16,0x511a00)
u.hook_add(UC_HOOK_CODE,lambda u,p,n,d:ret(u,12),begin=0x511a00,end=0x511a00)
w(u,SRC+0xf8,NEAR+0x400);w(u,NEAR+0x400,0x463250)
w(u,P+0x80,0x40000000);w(u,P+0x48,10)
u.reg_write(UC_X86_REG_ECX,B);invoke(u,0x43be70,3)
w(u,PKT+0x30,SRC);w(u,NEAR+0x54,1000);hit(DEST);assert r(u,NEAR+0x54)<1000
print('PASS eight passive effects and native leadership order entry')

# Exercise the actual native portrait table plus the load-completion entry.
# Every job uses its stock job frame. Named IDs survive repeat prestige.
candidate=SRC+0x4000
priorPortrait=r(u,ROWS+0x4e4*255+0xa8)
for kind in (1,3):
 for job in range(1,14):
    person(u,candidate,100 if kind==3 else 2,kind,2,99,65)
    w(u,candidate+0xa8,priorPortrait)
    assert invoke(u,'we_legacy_apply',candidate,job)
    row=ROWS+(job-1)*0x4e4
    assert bytes(u.mem_read(candidate+0xac,8))==bytes(u.mem_read(row+0xac,8))
    assert r(u,candidate+0xa8)==(priorPortrait if kind==3 else r(u,row+0xa8))
    assert r(u,candidate)==(100 if kind==3 else job)
# Round trip actual native 0xa8 writer and full character reader for every
# job. Only the empty equipment resolver is a boundary in this fixture.
rec=SRC+0x6000;restored=rec+0x900
u.hook_add(UC_HOOK_CODE,lambda u,p,n,d:ret(u,8),begin=0x4162b0,end=0x4162b0)
def cdecl(addr,*args):
    sp=0x13e0000;w(u,sp,STOP)
    for idx,val in enumerate(args):w(u,sp+4+idx*4,val)
    u.reg_write(UC_X86_REG_ESP,sp);u.emu_start(addr,STOP,count=300000)
    assert u.reg_read(UC_X86_REG_EIP)==STOP and u.reg_read(UC_X86_REG_ESP)==sp+4
    return u.reg_read(UC_X86_REG_EAX)
for i in range(13):
    p=ROWS+(255+i)*0x4e4
    flags=r(u,p+0x80);w(u,p+0x80,flags|0x40000000)
    assert cdecl(0x415c90,p,rec)==rec
    assert cdecl(0x415db0,rec,restored)==restored
    assert r(u,restored+0xa8)==r(u,p+0xa8) and r(u,restored)==256+i
    w(u,rec+0x80,flags);cdecl(0x415db0,rec,restored)
    assert r(u,restored+0xa8)==r(u,p+0xa8)
print('PASS 26 class transfers, 13 native encode/decode round trips and ordinary portrait controls')

p=ROWS+255*0x4e4
w(u,p+0x38,5);w(u,p+0x44,16384)
cdecl(0x415c90,p,rec);cdecl(0x415db0,rec,restored)
assert r(u,restored+0x44)==16384 and r(u,restored+0x38)==14
print('PASS eastern school mask survives native officer save and reload')

passive(0);order(0)
actor(SRC,0x46320c,A);actor(DEST,0x46320c,FOE,100)
w(u,SRC+0x15c,restored);w(u,restored+0xb4,83)
w(u,FOE+0x18,2);hit(DEST)
assert r(u,DEST+0x54)==1000
w(u,FOE+0x18,0);w(u,state(u)+996,1);hit(DEST)
assert r(u,DEST+0x54)==890,r(u,DEST+0x54)
print('PASS non-chief eastern skills and no damage against aircraft')
