"""Execute class 14 using actual game templates, save records and native entry points."""
from test_officer_legacy import *
def row(i):return ROWS+(i-1)*0x4e4
def fields(p,*offs):return tuple(r(u,p+k) for k in offs)
for i in [14,5,277,278]:
    print("Loaded",i,fields(row(i),0,8,0x38,0x44,0x48,0x50,0x58,0x64,0xa8,0xac,0xb0))
assert r(u,row(14)+0x38)!=14 and r(u,row(5)+0x38)==5
for i in (277,278):
    assert fields(row(i),0,0x38,0x44,0x50)==(i,14,16384,100)
    for off,idx in [(0xac,26),(0xb0,27)]:
        assert r(u,row(i)+off)==blob+0x300000+8+struct.unpack_from('<I',figure,8+idx*4)[0]
    assert r(u,row(i)+0xa8)!=r(u,row(14)+0xa8)
assert r(u,row(277)+0xa8)!=r(u,row(278)+0xa8)
print('PASS distinct template and protagonist, dedicated sprites and faces')
for ident,kind,job,mask,want_id,want_job in [
 (14,3,1,2,14,1),(14,3,14,16384,14,14),(14,3,5,16384,14,14),
 (277,3,14,16384,277,14),(277,3,5,16384,277,14),(5,1,5,32,5,5),
 (5,1,5,16384,278,14),(278,1,14,16384,278,14),(278,1,14,0,278,14),
 (5,1,5,16416,5,5),(277,3,5,32,277,5)]:
    u.mem_write(candidate,bytes(u.mem_read(row(ident),0x4e4)))
    for k,val in [(8,kind),(0x38,job),(0x44,mask),(0x48,38),(0x4c,21),(0x64,123),(0x54,65),(0x58,86)]:
        w(u,candidate+k,val)
    for _ in range(2):
        assert cdecl(0x415c90,candidate,rec)==rec
        assert cdecl(0x415db0,rec,candidate)==candidate
        got=fields(candidate,0,8,0x38,0x48,0x4c,0x64,0x54,0x58)
        assert got==(want_id,kind,want_job,38,21,123,65,86),(ident,job,got)
        assert r(u,candidate+0xa8)==r(u,row(want_id)+0xa8)
        if want_job==14:
            assert fields(candidate,0x44,0xac,0xb0)==fields(row(278),0x44,0xac,0xb0)
        else:assert r(u,candidate+0x44)==mask
    assert fields(rec,0,0x38)==(want_id,want_job)
print('PASS 22 native round trips including old samurai, marines and protagonist')
orig=u
u=ready()
u.mem_map(CM,0x60000);u.mem_write(CM,bytes(orig.mem_read(CM,0x60000)))
w(u,0x4880e8,CM)
def rand(v,addr,n,d):
    v.reg_write(UC_X86_REG_EAX,4);ret(v)
u.hook_add(UC_HOOK_CODE,rand,begin=0x45046d,end=0x45046d)
for j in range(1,15):
    p=candidate
    u.mem_write(p,bytes(u.mem_read(row(278 if j==14 else j),0x4e4)))
    w(u,p+0x48,1);w(u,p+0x4c,3*r(u,p+0x50))
    pay=invoke(u,0x414fa0,p)
    u.reg_write(UC_X86_REG_EAX,p);u.emu_start(0x42117c,0x421186,count=20)
    speed=u.reg_read(UC_X86_REG_EAX)
    before=r(u,p+0x64)
    invoke(u,0x414fc0,p)
    assert fields(p,0x48,0x4c)==(4,0) and r(u,p+0x64)>before,(j,fields(p,0x48,0x4c,0x64))
    if j==14:assert (speed,pay,invoke(u,0x414fa0,p))==(14,130,520)
print('PASS native level, wage and movement tables, jobs 1..14')
u=orig
item=SRC+0x7900
w(u,item+0x2c,0xffff)
for job in (5,14):
    w(u,p+0x38,job);w(u,p+0x44,1<<job)
    for slot,typ,ident in [(0,0,83),(0,0,1),(1,1,20)]:
        w(u,item,ident);w(u,item+0x24,typ)
        assert cdecl(0x415a50,p,slot,item)==(0 if slot or (job==14)==(ident==83) else 2)
print('PASS manual gear gates with broad item masks')
