"""Actual PE: world object, map registration, movement, save hook and battle handoff."""
import sys
if '--integrated' not in sys.argv:sys.argv.append('--integrated')
from test_world_event_actions import *
from terrain import routes
from collections import Counter
EX=manifest['world_events']['exports']
SYNC=int(EX['we_march_sync'],16)
W=0x13c0000;S=W+0x3000;HEAD=W+0x480;O=W+0x600;Q=W+0x800;HOME=0x1350000
HOURS=0x48d388
paths=list(routes())
def init(f=1,city=25,rank=2):
 u=fixture()
 home,_,start,end,seq=paths[8+(f-1)*61+city-2]
 for p,v in [(0x48c3d8,W),(W+0x3d4,HEAD),(HEAD,HEAD),(HEAD+4,HEAD),
    (W+0x23c,O),(O+0x7c,HOME),(HOME+4,home),(O+0x34,start%240),(O+0x38,start//240),
    (W+0x240,Q),(Q+0x7c,TOWN),(TOWN+4,city),(Q+0x34,end%240),(Q+0x38,end//240),
    (S+1304,f),(S+968,city),(S+972,151),(S+716+4*city,rank),(HOURS,144*24)]:
    w(u,p,v)
 # Fake only the resource manager, path cache, and graphics interfaces.
 # Execute game actor creation/registration, coordinate setter, native
 # list lookup, removal, battle constructor and unit disposal.
 u.shown=[];u.saved=[]
 def edge(v,pc,size,d):
    sp=v.reg_read(UC_X86_REG_ESP);obj=v.reg_read(UC_X86_REG_ECX)
    if pc in (0x41d080,0x41d0f0,0x41f4f0,0x413e00):ret(v)
    elif pc==0x41d160:ret(v,4)
    elif pc==0x413f80:ret(v,8)
    elif pc==0x41efd0:v.shown.append(obj);ret(v)
    elif pc==0x4502c9:
        data=r(v,sp+4);sz=r(v,sp+8)
        v.saved.append(bytes(v.mem_read(data,sz)));v.reg_write(UC_X86_REG_EAX,1);ret(v)
    elif pc==0x4205c0:ret(v,4)
 for pc in (0x41d080,0x41d0f0,0x41f4f0,0x413e00,0x41d160,0x413f80,0x41efd0,0x4502c9,0x4205c0):
    u.hook_add(UC_HOOK_CODE,edge,begin=pc,end=pc)
 for town in (O,Q):w(u,town,W+0xb00);w(u,W+0xb10,0x4205c0)
 return u,seq
def check(u,ac):
 a=r(u,ac+0x808)
 assert r(u,a+0x10)==ac and r(u,a+4)==HOME and r(u,a+8)==0
 assert r(u,ac)==0x4619e8 and r(u,ac+12)==manifest['march']['id']
 assert r(u,W+0xac)==ac and r(u,W+0x3d8)==1 and r(u,r(u,HEAD)+8)==ac
 assert call(u,0x420f70,a,this=W)==ac
 assert all(not r(u,W+0x84+4*k) for k in range(9))
 assert all(not r(u,HOME+0x50654+4*k) for k in range(15))
 return a
def advance(u,ac,hour):
 w(u,HOURS,144*24+hour)
 u.reg_write(UC_X86_REG_EAX,ac);u.reg_write(UC_X86_REG_EBX,W)
 u.reg_write(UC_X86_REG_ESP,0x13e0000)
 u.emu_start(0x421f1f,0x421f2e,count=20000)
 assert u.reg_read(UC_X86_REG_EIP)==0x421f2e and u.shown[-1]==ac
def xy(u,ac):return (r(u,ac+0x34),r(u,ac+0x38))
def noarmies(u):
 assert not r(u,W+0x3d8) and not r(u,W+0xac) and r(u,HEAD)==r(u,HEAD+4)==HEAD
 assert len(u.freed)==len(set(u.freed)),u.freed
def freed_all(u,except_=0):
 assert Counter(u.freed)==Counter(a for a,sz in u.allocs if a!=except_), (u.freed,u.allocs)
u,seq=init()
ac=call(u,SYNC,S);assert ac
a=check(u,ac)
print("PASS actor registered with world",hex(ac),hex(a),r(u,a+0x1c),r(u,a+0x20),xy(u,ac))
for h in range(145):
 advance(u,ac,h)
 if 0<h<144:
    p=seq[((len(seq)-1)*h+72)//144]
    assert xy(u,ac)==(p%240,p//240),(h,xy(u,ac),p)
 assert xy(u,ac)==xy(u,a-8)
 assert r(u,ac+0x2c)==32*r(u,ac+0x34)+16
 assert r(u,ac+0x30)==32*r(u,ac+0x38)+16
assert xy(u,ac)==xy(u,Q) and not r(u,ac+0x28)
assert call(u,SYNC,S)==ac and check(u,ac)==a
w(u,HOURS,151*24)
assert not call(u,SYNC,S)
noarmies(u);freed_all(u)
print('PASS 145 hour positions off camera, siege, timeout, exact cleanup')

def save_map(v):
 # Enter at actual serializer call, with file stream pushed by caller.
 v.saved.clear();v.reg_write(UC_X86_REG_ESP,0x13e0000)
 v.reg_write(UC_X86_REG_ECX,W);v.reg_write(UC_X86_REG_ESI,0x1234)
 v.emu_start(0x4011ef,0x4011f5,count=50000)
 assert v.reg_read(UC_X86_REG_EIP)==0x4011f5 and v.reg_read(UC_X86_REG_ESP)==0x13e0000
 assert len(v.saved)==1 and len(v.saved[0])==56
 return struct.unpack('<14I',v.saved[0])
u,path=init()
raw=save_map(u)
ac=call(u,SYNC,S);a=check(u,ac)
advance(u,ac,64)
w(u,W+0x80,ac)
assert save_map(u)==raw and r(u,W+0x80)==ac
assert check(u,ac)==a
v,_=init()
v.mem_write(S,bytes(u.mem_read(S,3456)));w(v,HOURS,r(u,HOURS))
w(v,S+816,3) # changing militia during the march must not reroll its composition
other=call(v,SYNC,S);foe=check(v,other)
assert xy(v,other)==xy(u,ac)
assert r(v,foe+0x1c)==r(u,a+0x1c) and r(v,foe+0x20)==r(u,a+0x20)
w(v,S+1044,1)
assert not call(v,SYNC,S);noarmies(v);freed_all(v)
print('PASS native map writer excludes private references, reload resumes position, peace releases')
old=bytes(u.mem_read(a,0x55b0))
u.fail[0]=0xe54
assert call(u,'march_battle',ARMY,25*256+40,ac)==0
assert check(u,ac)==a and bytes(u.mem_read(a,0x55b0))==old and not u.freed
u.fail[0]=0
assert call(u,'march_battle',ARMY,25*256+40,ac)==1
noarmies(u)
board=u.frames[-1];assert r(u,board+0x50)==a and r(u,board+0x4c)==ARMY
assert not r(u,a+0x10) and not r(u,W+0x80)
assert a not in u.freed
call(u,'destroy',a);freed_all(u,board)
print('PASS failed interception keeps formation, successful board owns original army')
for i in range(1,7):
 u,path=init(i,25,1+(i%3))
 ac=call(u,SYNC,S);a=check(u,ac)
 assert r(u,a)==(12,14,15,16,18,20)[i-1]
 advance(u,ac,72)
 assert r(u,r(u,a+0x34)+0x48)==30+(i%3)*10
 assert call(u,SYNC,S)==ac
 call(u,0x420b70,ac,this=W);noarmies(u);freed_all(u)
print("PASS all six enemy homes, three formation levels and world teardown")
u,path=init()
for k in range(100):w(u,W+0xac+k*4,O)
assert call(u,SYNC,S)==0 and not u.allocs
for k in range(100):w(u,W+0xac+k*4,0)
u.fail[0]=0xfc4+28
assert call(u,SYNC,S)==0;noarmies(u);freed_all(u)
u.fail[0]=0
ac=call(u,SYNC,S);a=check(u,ac)
assert not call(u,'march_battle',ARMY,25*256+40,O)
assert check(u,ac)==a
w(u,S+968,0);assert not call(u,SYNC,S);noarmies(u);freed_all(u)
print('PASS registry full, allocation failure, retry, invalid ownership, canceled march')
