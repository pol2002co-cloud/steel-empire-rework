"""Execute the real personnel menu, player transfer and retirement guards."""
from test_command import *
def arrive(u,foe,city,ident=0,lv=42):
 w(u,state(u)+8,106) # Next xorshift result ends in 04. Capture succeeds.
 for addr,value in [(foe,city-51),(foe+4,tp(city)),(foe+8,tp(city)),(foe+0x14,1),(foe+0x1c,1)]:w(u,addr,value)
 p=0x1406000
 for off,val in [(0,ident or 1),(8,3 if ident else 1),(0x38,2),(0x48,lv),(0x54,100)]:w(u,p+off,val)
 w(u,foe+0x34,p);w(u,foe+0xfc,p)
 invoke(u,"we_raid_contact",army(1),foe)
def fight(u,*args):
 arrive(u,*args)
 invoke(u,'we_raid_win',args[0])
def roster(u,city=1):
 t=tp(city);h=r(u,t+0x50a4c);n=r(u,h);out={}
 while n!=h:
  p=r(u,n+8);out[r(u,p)]=p;n=r(u,n);assert len(out)<300
 assert len(out)==r(u,t+0x50a50)
 return out
def reject(u,ident,ret):
 sp=0x13de000
 for off,val in [(0,ret),(4,ident),(8,0),(12,0x44b639)]:w(u,sp+off,val)
 u.reg_write(UC_X86_REG_ECX,tp(1));u.reg_write(UC_X86_REG_ESP,sp)
 u.emu_start(0x436db0,ret,count=40000)
 assert u.reg_read(UC_X86_REG_EIP)==ret and u.reg_read(UC_X86_REG_ESP)==sp+8 and u.reg_read(UC_X86_REG_EAX)==0
def prepare(u):
 rows(u)
 def rng(v,pc,size,d):
  v.reg_write(UC_X86_REG_EAX,33);ret(v)
 u.hook_add(UC_HOOK_CODE,rng,begin=0x45046d,end=0x45046d)
 return state(u)
def bar(u,id):return invoke(u,'we_recruit_bar',tp(1),id)
for city,ident in zip((63,65,66,67,69,71),(113,21,93,100,38,82)):
 u=ready(heroes=0,generics=0);s=prepare(u);f=army(7)
 w(u,tp(city)+0xa0,ROWS+(ident-1)*0x4e4)
 arrive(u,f,city);assert not bar(u,ident)
 invoke(u,'we_raid_win',f);assert bar(u,ident)
 assert not roster(u)
 invoke(u,'we_tick',PARENT)
 assert r(u,r(u,tp(city)+0xa0))==30
 before=r(u,CASH[0])
 cmd(u,2,4,0,0,0)
 p=roster(u)[ident]
 assert r(u,p+8)==3 and r(u,p+0x54)>0 and r(u,p+0x48)>=42,(ident,values(u,p+0x48,6))
 assert r(u,CASH[0])<before
 assert invoke(u,'we_native_lord',tp(city),0)==ROWS+(ident-1)*0x4e4
 print('PASS headquarters',ident,name(u,p+0x18),r(u,p+0x48),r(u,p+0x54))
u=ready(heroes=0,generics=0);s=prepare(u);f=army(7);w(u,CASH[0],0)
fight(u,f,66,64);fight(u,f,66,64)
cmd(u,2,4,0,0,0);assert not roster(u) and bar(u,64)
w(u,CASH[0],500000);cmd(u,2,4,0,0,0)
assert list(roster(u))==[64] and r(u,CASH[0])==290000
p=roster(u)[64]
for k in range(4):w(u,p+0xb4+k*0x10c,0)
cmd(u,2,1,0,0);assert roster(u)
cmd(u,2,1,0,1)
assert not roster(u) and r(u,s+3384)&1 and bar(u,64)
reject(u,64,0x42bf5d);reject(u,64,0x436dab)
assert not bar(u,14) and not bar(u,63)
print('PASS field capture, funds, duplicates, cancellation, permanent dismissal, tavern + story')
u=ready(heroes=1,generics=0);s=prepare(u);p=u.exp_heroes[0];w(u,p,46)
for off in (0x10,0x14,0xb4):
 w(u,p+off,1);cmd(u,2,1);assert 46 in roster(u);w(u,p+off,0)
w(u,p,14);cmd(u,2,1);assert 14 in roster(u)
w(u,p,46);cmd(u,2,1,0,1);assert not roster(u) and bar(u,46)
print('PASS original hero, active assignment, equipment and protagonist protection')
u=ready(heroes=0,generics=0);s=prepare(u);f=army(7)
w(u,s+1272,4);fight(u,f,66,46);assert not bar(u,46)
w(u,s+1272,0);w(u,f+0x55ac,0x57454231);fight(u,f,66,46);assert not bar(u,46)
w(u,f+0x55ac,0)
for j in range(8):fight(u,f,66,46+j)
assert [bool(bar(u,x)) for x in range(46,54)]==[True]*7+[False]
cmd(u,2,4,0,0,1,1);assert not bar(u,46)
assert not roster(u)
print('PASS capture preference / simulated battles / seven places / confirmed release')
