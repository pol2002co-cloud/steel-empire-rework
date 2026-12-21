"""Use actual lord installation, original quest lists and both native dialogue paths."""
from test_expedition_native import *

MAN, HEAD, NODE, TEXT, LORDS, MODELS = 0x1180000,0x1181000,0x1182000,0x1183000,0x1184000,0x1185000
QUEST = NODE+8

def build_world():
    u=ready()
    s=state(u)
    w(u,0x4880e8,LORDS);w(u,LORDS,120);w(u,LORDS+4,MODELS)
    for i in range(1,121):
        p=MODELS+(i-1)*0x4e4
        w(u,p,i)
        u.mem_write(p+24,('Officer%d'%i).encode()+b'\0')
    w(u,G+94*4,0x43504e31);w(u,G+96*4,1)
    w(u,s+1040,2)
    w(u,s+548,1);w(u,s+572,30)  # One garrison and the idle Forum officer as governor.
    u.mem_write(s+1336,b'\x07')
    for id in (2,6,63):
        t=tp(id)
        w(u,t+0x10,6 if id!=6 else 4)
        w(u,t+8,12 if id==63 else 2)
        w(u,t+0xa0,MODELS+0x4e4*112)
    station(u,army(1),2)
    w(u,hero(1),14)
    invoke(u,'we_tick',PARENT)
    assert r(u,tp(63)+0xa0)==MODELS+29*0x4e4
    for id in (2,6,63):
        assert invoke(u,'we_native_lord',tp(id),2)==1,id
    w(u,0x48d394,MAN);w(u,MAN+4,HEAD);w(u,HEAD,HEAD);w(u,HEAD+4,HEAD)
    def boundary(u,pc,size,data):
        sp=u.reg_read(UC_X86_REG_ESP)
        if pc==0x406000:
            u.reg_write(UC_X86_REG_EIP,PRINTF)
        elif pc==0x434f00:
            city=r(u,sp+4)
            u.mem_write(r(u,sp+8)+16,bytes(u.mem_read(tp(city)+20,32)))
            u.reg_write(UC_X86_REG_EAX,1)
            ret(u,8)
        elif pc in (0x45046d,0x4466e0):
            u.reg_write(UC_X86_REG_EAX,0 if pc==0x45046d else 2)
            ret(u)
    for pc in (0x406000,0x434f00,0x45046d,0x4466e0):
        u.hook_add(UC_HOOK_CODE,boundary,begin=pc,end=pc)
    return u

def audience(u,id):
    u.mem_write(TEXT,bytes(512))
    u.reg_write(UC_X86_REG_ECX,MAN)
    q=invoke(u,0x448000,tp(id),TEXT)
    return name(u,TEXT),q

def notice(u):
    sp=0x13e0000
    w(u,sp,STOP)
    for i,v in enumerate((QUEST,TEXT,0,0,0,0,0)):w(u,sp+4+i*4,v)
    u.mem_write(TEXT,bytes(512))
    u.reg_write(UC_X86_REG_ESP,sp)
    u.emu_start(0x449350,STOP,count=100000)
    assert u.reg_read(UC_X86_REG_ESP)==sp+4
    return name(u,TEXT)

def retaliation(u):
    # Stop before the regular Forum warning, after the attacking lord's line.
    spoken=[]
    def speaker(u,pc,size,data):
        sp=u.reg_read(UC_X86_REG_ESP)
        spoken.append(name(u,r(u,sp+12)))
        ret(u,12)
    h=u.hook_add(UC_HOOK_CODE,speaker,begin=0x442ad0,end=0x442ad0)
    u.reg_write(UC_X86_REG_ESP,0x13e0000)
    u.reg_write(UC_X86_REG_EDI,ap(63))
    u.emu_start(0x41b532,0x41b558,count=100000)
    assert u.reg_read(UC_X86_REG_EIP)==0x41b558 and u.reg_read(UC_X86_REG_ESP)==0x13e0000
    u.hook_del(h)
    return spoken

u=build_world()
for id in (63,2,6):
    line,q=audience(u,id)
    assert not q and '아군' in line and f'도시{id}' in line,(id,line,q)
    w(u,tp(id)+0x509f4,1)
    assert audience(u,id)==(line,0)
    assert r(u,tp(id)+8)==(12 if id==63 else 2)
assert not retaliation(u)
print('PASS allied HQ governor, capital, provincial lord and no self-threat on retaliation')

w(u,MAN+8,1)
w(u,HEAD,NODE);w(u,HEAD+4,NODE);w(u,NODE,HEAD);w(u,NODE+4,HEAD)
for status in (0,1,2,3):
    u.mem_write(QUEST,struct.pack('<6I',status,0,2,2,6,15))
    w(u,QUEST+0x124,11700)
    original=bytes(u.mem_read(QUEST,300))
    line=notice(u)
    assert '아군' in line and '도시6' in line,(status,line)
    if status:
        text,q=audience(u,6 if status==3 else 2)
        assert q==QUEST and '아군' in text,(status,text,q)
        if status!=2:assert '11700' in text,(status,text)
        if status!=1:assert '11700' in line,(status,line)
    assert bytes(u.mem_read(QUEST,300))==original
w(u,QUEST,0);w(u,QUEST+0x14,1)
assert '아군' in notice(u) and '고용' not in notice(u)
print('PASS native occupation report, offer, reminder, victory and reward amounts')

for i in range(1,5):station(u,army(i),1)
w(u,G+96*4,0)
invoke(u,'we_tick',PARENT)
assert invoke(u,'we_native_lord',tp(63),2)==12
assert '아군' not in audience(u,63)[0]
assert len(retaliation(u))==1
w(u,QUEST+0x14,15)
assert '고용' in notice(u) and '블랙크로우' in notice(u)
print('PASS restoring the former lord and non-allied announcements')
