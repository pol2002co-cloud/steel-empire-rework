from test_simulation import *
def cmd(u,*seq):
 w(u,PARENT+0x50,tp(1));u.data['answers']=[4,*seq];u.data['default_answer']=-1
 invoke(u,'we_city_services',PARENT)
 assert not u.data['answers'],(seq,u.data['selections'][-3:])
def rows(u):
 u.mem_map(CM,0x60000);w(u,0x4880e8,CM);w(u,CM,278);w(u,CM+4,ROWS)
 u.mem_write(ROWS,bytes(loader.mem_read(ROWS,278*0x4e4)))
u=ready();ptr=state(u)
cmd(u,4,0,3,1,4)
assert r(u,ptr+1272)==17 and invoke(u,"we_auto_disabled")==1
cmd(u,4,3,1,4)
assert invoke(u,"we_auto_disabled")==0
w(u,ptr+1316,1);w(u,ptr+428,r(u,HOURS)//24+90);w(u,CASH[0],50000);rows(u)
cmd(u,2,0,0,0)
assert not r(u,ptr+1316) and r(u,ptr+460)==1 and not r(u,CASH[0])
assert r(u,r(u,r(u,MASTERS+4)+8))==269
print("PASS command preferences, half price and one contract")
u=ready();ptr=state(u)
w(u,ptr+1040,1);w(u,ptr+816,2)
w(u,tp(25)+8,3);w(u,tp(25)+0x10,0)
w(u,ptr+1308,r(u,HOURS)//24)
invoke(u,"we_tick",PARENT)
assert 1<=r(u,ptr+1304)<=6 and r(u,ptr+1308)>0,values(u,ptr+1304,8)
shift(u,7);invoke(u,"we_tick",PARENT)
assert r(u,ptr+1312)==25
cmd(u,3,0,-1)
print("PASS empire invasion, loss, recapture order")
u=ready();ptr=state(u);rows(u)
w(u,ptr+1272,0)
w(u,CASH[0],80000)
cmd(u,0,0,0)
assert r(u,ptr+1288)==1
shift(u,7);invoke(u,"we_tick",PARENT)
assert r(u,ptr+1288)==0 and r(u,CASH[0])==60000,(values(u,ptr+1284,3),r(u,CASH[0]))
print("PASS training and completion")
def levels(seq):
 u=ready();p=u.exp_heroes[0]
 w(u,p+0x38,3);w(u,p+0x48,20);w(u,p+0x50,100)
 seed=[73]
 def rng(u,a,n,d):
  seed[0]=(seed[0]*1103515245+12345)&0x7fffffff
  u.reg_write(UC_X86_REG_EAX,seed[0]>>16);ret(u)
 u.hook_add(UC_HOOK_CODE,rng,begin=0x45046d,end=0x45046d)
 for count in seq:
  sp=0x13ee000;end=0x5ff000
  w(u,sp,end);w(u,sp+4,p);w(u,sp+8,count)
  u.reg_write(UC_X86_REG_ESP,sp);u.emu_start(0x415010,end,count=30000)
  assert u.reg_read(UC_X86_REG_EIP)==end
 assert r(u,p+0x48)==30
 return values(u,p+0x48,11),seed
assert levels([10])==levels([1]*10)
print('PASS +10 matches 10 individual level gains')

u=ready(heroes=0,generics=2);ptr=state(u)
w(u,u.exp_generics[0]+0xb4,1)
cmd(u,2,1,0,0);assert r(u,tp(1)+0x50a5c)==2
cmd(u,2,1,0,1);assert r(u,tp(1)+0x50a5c)==1 and r(u,r(u,WAITING)+8)==u.exp_generics[0]
print("PASS release cancellation, protected equipped unit, reserve count")
u=ready();ptr=state(u);cmd(u,2,2)
assert r(u,ptr+1328)==1
w(u,B+0x4c,A);w(u,B+0x50,FOE)
for x,group,j in [(SRC,A,0),(FAR,A,0),(NEAR,FOE,60),(DEST,FOE,110)]:
 for off,v in ((0,0x46320c),(4,B),(8,group),(0x138,1),(0x54,1000),(0x20,j)):w(u,x+off,v)
for add,v in [(B+0x228,SRC),(B+0x22c,FAR),(B+0x36c,NEAR),(B+0x370,DEST),(FAR+0x160,NEAR),(SRC+0x15c,P),(P+0x38,14),(P+0x44,0x4000),(P+0xb4,83)]:w(u,add,v)
assert invoke(u,'we_target',SRC,DEST,1)==NEAR
assert invoke(u,'we_target',SRC,DEST,0)==DEST
w(u,FOE+0x18,2)
assert not invoke(u,'we_target',SRC,DEST,0)
for start,end in [(0x43e3c5,0x43e3ce),(0x43e3dd,0x43e3e3)]:
 for airborne in (1,0):
  w(u,FOE+0x18,airborne*2)
  w(u,SRC+0x160,123)
  sp=0x13ee000
  for reg,val in ((UC_X86_REG_ESI,SRC),(UC_X86_REG_EAX,DEST),(UC_X86_REG_ECX,DEST),(UC_X86_REG_EDX,3),(UC_X86_REG_ESP,sp)):u.reg_write(reg,val)
  u.emu_start(start,end,count=200000)
  assert u.reg_read(UC_X86_REG_EIP)==end and u.reg_read(UC_X86_REG_ESP)==sp
  assert r(u,SRC+0x160)==(0 if airborne else NEAR if start==0x43e3c5 else DEST)
  if start==0x43e3c5:assert r(u,SRC+0x10)==(1 if airborne else 3)
print('PASS both infantry target paths and focus switch')
u=ready();ptr=state(u);w(u,ptr+12,7)
assert invoke(u,'we_test_ex_recipe',0)
cmd(u,1,1)
assert r(u,ptr+1300)==5
paid=tuple(r(u,p) for p in CASH)
shift(u,1);invoke(u,"we_tick",PARENT)
assert paid==tuple(r(u,p) for p in CASH)
w(u,ptr+328,0);shift(u,1);invoke(u,"we_tick",PARENT)
assert r(u,ptr+1300)==4 and r(u,ptr+328)==1
cmd(u,1,1)
assert not r(u,ptr+1300) and r(u,ptr+328)==1
print("PASS production repeat with no double payment, cancellation keeps started machine")

# First army moves on a cyclic route, returning to the city it just left.
u=ready();ptr=state(u)
for city in range(2,63):w(u,tp(city)+8,1)
for city in (25,26,27):
 w(u,tp(city)+8,3);w(u,tp(city)+0x10,0)
w(u,PARENT+0x50,tp(25));w(u,CASH[0],500000)
orders(u,2,3,0,0)
for ad,val in [(ptr+1128,25),(ptr+1132,27)]:w(u,ad,val)
for dest in (27,25,27,25):
 shift(u,9);invoke(u,'we_tick',PARENT)
 assert r(u,ptr+632)==dest,(dest,r(u,ptr+632))
w(u,tp(27)+0x10,1)
shift(u,9);invoke(u,'we_tick',PARENT)
assert r(u,ptr+632)==26
print('PASS return legs, repeated route and diversion')
u=ready();ptr=state(u);rows(u)
panel=0x13b0000;camera=panel+0x400;event=panel+0x800
w(u,HOURS,120*24)
for addr,val in [(panel,0x461954),(panel+12,640),(panel+16,480),(panel+0x38,camera),(ptr+460,254),(ap(25)+0x34,4),(ap(25)+0x38,3),(ap(26)+0x34,10),(ap(26)+0x38,3),(event,110),(event+4,152),(event+0x14,2)]:w(u,addr,val)
u.data['answers']=[1]
assert invoke(u,'we_party_pick',panel,event) and not u.data['answers']
shift(u,27)
assert not invoke(u,'we_party_pick',panel,event)
w(u,event,231);w(u,event+4,114);u.data['answers']=[1]
assert invoke(u,'we_party_pick',panel,event) and not u.data['answers']
print('PASS moving mercenary shield, click position, encounter cancel')
u=ready();ptr=state(u);rows(u)
p=u.exp_heroes[0];dst=ROWS+6*0x4e4
w(u,p+0x48,51);w(u,p+0x38,1);w(u,p+0x58,70)
for off in [0x60,0x64,0x6c,0x70]:w(u,p+off,20)
before=values(u,p+0x54,8);w(u,ptr+1272,8)
invoke(u,"we_promote",p,dst)
assert values(u,p+0x54,8)==before
w(u,ptr+1272,0);invoke(u,'we_promote',p,dst)
after=values(u,p+0x54,8)
assert all(a>=b for a,b in zip(after,before)) and before!=after,(before,after)
print('PASS promotion growth switch, increased late promotion')
