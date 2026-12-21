"""Run the integrated kingdom council, battle transitions and native lord hooks."""
from test_command import *
from unicorn.x86_const import UC_X86_REG_EFLAGS

CAP=(2,7,16,19,27,31,40,46,53,57)
LORD=(104,15,160,197,158,94,150,240,116,67)
GOAL=(6,12,17,20,26,33,41,47,54,59)
RANK=(1,1,1,2,2,1,2,2,2,2)
LEVEL=(45,50,52,60,85,62,80,68,78,74)
PROFILE=((32,33,34),(33,34,36),(40,34,37),(34,36,38),(),(33,37,38),(),(34,36,39),(36,38,39),(34,37,39))
def model(n):return ROWS+(n-1)*0x4e4
def council(u,i,*tail):
 cmd(u,3,4,3,*([3]*(i//3)),i%3,*tail)
def tick(u):invoke(u,'we_tick',PARENT)
def settle_nation(u,n):
 w(u,G+81*4,n);tick(u)
 assert r(u,G+81*4)==0
def flags(u,s,i):return u.mem_read(s+1336+i,1)[0]
def gates(u,s,k):return u.mem_read(s+4624+k,1)[0]
def conquer(u,i):
 s=state(u)
 if i in (4,6):
  before=len(u.data['battles'])
  council(u,i,0)
  assert len(u.data['battles'])==before
  return
 for stage in range(gates(u,s,6+i),3):
  council(u,i,0)
  assert r(u,s+392)==1 and not(flags(u,s,i)&1),(i,stage,u.data['texts'][-2:])
  assert u.data['battles'][-1][1]==PROFILE[i][stage]*256+LEVEL[i]-4+7*stage
  settle_nation(u,3)
  assert gates(u,s,6+i)==stage+1
  if stage<2:assert not flags(u,s,i)&1
def owner(u,t):return invoke(u,'we_native_lord',t,2)
def hook(u,pc,size,reg,t,res):
 sp=0x13dd000
 u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(reg,t)
 u.reg_write(UC_X86_REG_EFLAGS,0x247)
 u.emu_start(pc,pc+size,count=50000)
 assert u.reg_read(UC_X86_REG_EIP)==pc+size
 assert u.reg_read(UC_X86_REG_ESP)==sp and u.reg_read(UC_X86_REG_EFLAGS)&0x45==0x45
 return u.reg_read(res)
def fixture(i,u=None):
 if u is None:u=ready()
 s=state(u);rows(u)
 for j in range(1,5):station(u,army(j),1)
 c=CAP[i];t=tp(c);g=tp(GOAL[i])
 for target,ident,flag in [(t,LORD[i],14),(g,105,4)]:
  w(u,target+8,i+2);w(u,target+0x10,flag)
  # Resident is separate from the global character template.
  p=target+0x56700
  u.mem_write(p,bytes(u.mem_read(model(ident),0x4e4)))
  w(u,target+0xa0,p)
  h=target+0x56d00
  w(u,target+0x50a4c,h);w(u,target+0x50a50,1)
  w(u,h,h+16);w(u,h+16,h);w(u,h+24,p)
 w(u,s+1040,2);tick(u);station(u,army(1),c)
 w(u,hero(1),14)
 w(u,s+12,r(u,s+12)|0x380)
 w(u,G+88*4,0x494d5032);w(u,G+89*4,32)
 w(u,G+10*4,10)
 return u,s,t,g

for i,c in enumerate(CAP):
 u,s,t,g=fixture(i);cash=r(u,CASH[0]);old=r(u,t+0xa0)
 assert r(u,old)==LORD[i]
 station(u,army(1),1);station(u,army(4),c)
 council(u,i);assert not u.data['battles'] and not flags(u,s,i)
 station(u,army(1),c)
 if i in (4,6,8):
  addr,locked,done=[(s+12,0x280,0x380),(G+8*4,3,10),(G+10*4,2,10)][(4,6,8).index(i)]
  w(u,addr,locked);council(u,i)
  assert not flags(u,s,i) and not u.data['battles']
  w(u,addr,done)
 conquer(u,i)
 assert flags(u,s,i)&1 and owner(u,t)==1 and r(u,t+0xa0)==model(14),(i,flags(u,s,i),u.data['texts'][-3:])
 assert owner(u,g)==i+2 and r(u,t+8)==i+2
 assert hook(u,0x435e92,6,UC_X86_REG_EBX,t,UC_X86_REG_EAX)==old
 assert hook(u,0x438624,9,UC_X86_REG_ECX,t,UC_X86_REG_EDX)==1
 assert r(u,t+0x509a4)==1
 w(u,s+716+GOAL[i]*4,RANK[i]);tick(u);tick(u)
 assert flags(u,s,i)&7==7 and owner(u,g)==1 and r(u,g+0xa0)==model(14)
 assert r(u,CASH[0])==cash+LEVEL[i]*10000,(i,r(u,CASH[0]),cash)
 station(u,army(2),c);station(u,army(1),1);tick(u)
 assert r(u,t+0xa0)==model(16)
 station(u,army(2),1);tick(u)
 assert owner(u,t)==i+2 and r(u,t+0xa0)==old and r(u,g+0xa0)==g+0x56700,(i,flags(u,s,i),owner(u,t),hex(r(u,t+0xa0)),hex(old),hex(r(u,g+0xa0)))
 assert flags(u,s,i)&7==4
 before=len(u.data['battles'])
 station(u,army(1),c);tick(u)
 assert owner(u,t)==1 and len(u.data['battles'])==before
 assert r(u,CASH[0])==cash+LEVEL[i]*10000
 print('PASS country',i+2,'civilian, victory, lord, succession, withdrawal, one reward')
u,s,t,g=fixture(8)
conquer(u,8)
assert hook(u,0x44b10f,6,UC_X86_REG_ESI,t,UC_X86_REG_EAX)==t+0x56700
assert r(u,t+0xa0)==t+0x56700
w(u,t+0xa0,model(93));w(u,G+10*4,4)
tick(u);assert r(u,t+0xa0)==model(93) and owner(u,t)==10
w(u,t+0xa0,t+0x56700);w(u,G+10*4,10)
tick(u);assert r(u,t+0xa0)==model(14)
print('PASS SetLord restores the resident before the original event, then resumes')
u,s,t,g=fixture(0)
w(u,s+1040,0);council(u,0);assert not u.data['battles']
w(u,s+1040,1);u.data['battle_fail']=True;council(u,0,0)
assert not r(u,s+392) and not flags(u,s,0)
u.data['battle_fail']=False
for outcome in (1,2):
 council(u,0,0);settle_nation(u,outcome)
 assert owner(u,t)==2 and not (flags(u,s,0)&1)
print('PASS empire gate / launch failure / defeat / retreat')
for k,(hq,leader) in enumerate(zip([63,65,66,67,69,71],[113,21,93,100,38,82])):
 u,s,t,g=fixture(0);h=tp(hq);w(u,h+0xa0,model(leader))
 w(u,G+94*4,0x43504e31);w(u,G+96*4,1<<k)
 w(u,s+1304,k+1);w(u,s+1312,6);w(u,s+3412,2);w(u,g+8,hq-51);w(u,g+0x10,5)
 tick(u)
 assert owner(u,h)==1 and r(u,g+0xa0)==model(leader)
 w(u,G+96*4,0);w(u,s+968,6);w(u,s+392,1);w(u,s+976,1);w(u,s+SAVE_BYTES+28,1)
 settle_nation(u,3)
 assert r(u,h+0xa0)==model(leader) and r(u,g+0xa0)==g+0x56700 and owner(u,g)==2
print("PASS all six enemy governments and strategic recapture")

# Integrated remote service route. No direct write to the goal's militia.
u,s,t,g=fixture(0)
conquer(u,0)
station(u,army(2),6);w(u,PARENT+0x50,g)
before=r(u,CASH[0])
u.data['answers']=[4,3,0,1,0]
invoke(u,'we_city_services',PARENT)
assert not u.data['answers'] and r(u,s+716+6*4)==1
tick(u)
assert owner(u,g)==1 and r(u,CASH[0])==before-200000+450000
w(u,g+8,15);w(u,g+0x10,5);tick(u)
assert owner(u,g)==15 and owner(u,t)==1
w(u,g+8,2);w(u,g+0x10,4);tick(u)
assert owner(u,g)==1 and r(u,CASH[0])==before+250000
station(u,army(3),7)
w(u,tp(7)+8,3);w(u,tp(7)+0x10,14);w(u,tp(7)+0xa0,model(15))
conquer(u,1)
assert owner(u,tp(7))==1 and owner(u,t)==1
station(u,army(1),1);tick(u)
assert owner(u,t)==2 and owner(u,tp(7))==1
print("PASS remote militia purchase / contested province / simultaneous realms")
