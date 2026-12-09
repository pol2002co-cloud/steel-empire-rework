"""Execute native quest lookup/generation, departure and target setters."""
from test_patch import *
Q=manifest['quest_convenience'];STOP=0x13df000
WORLD=0x1000000;TOWN=0x1010000;CITY=0x1070000;ACTOR=0x1071000
ARMY=0x1080000;PERSON=0x10e0000;MAN=0x1100000;HEAD=0x1101000
NODES=0x1102000;FRAME=0x1110000;DEST=0x1120000;DACTOR=0x1180000
QUEUE=int(Q['queue'],16);MAGIC=Q['magic'];checks=0

def call(u,name,args=(),ecx=0):
 sp=0x13f0000;w(u,sp,STOP)
 for i,v in enumerate(args):w(u,sp+4+i*4,v)
 u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(UC_X86_REG_ECX,ecx)
 u.emu_start(int(Q.get(name,name),16),STOP,count=300000)
 assert u.reg_read(UC_X86_REG_ESP)==sp+4+4*len(args),(name,hex(u.reg_read(UC_X86_REG_ESP)))
 return u.reg_read(UC_X86_REG_EAX)

def fixture(records=()):
 u=setup()
 for a,v in [(0x48c3d8,WORLD),(0x48d394,MAN),(MAN+4,HEAD),(MAN+8,len(records)),
             (HEAD,NODES if records else HEAD),(HEAD+4,NODES+(len(records)-1)*0x200 if records else HEAD),
             (WORLD+0x23c,CITY),(WORLD+0x240,DACTOR),(CITY+0x7c,TOWN),(DACTOR+0x7c,DEST),
             (TOWN,WORLD),(TOWN+4,2),(TOWN+8,2),(DEST+4,10),(FRAME,0x462738),(FRAME+0x50,TOWN),
             (ACTOR+0x808,ARMY),(ARMY,1),(ARMY+8,TOWN),(ARMY+0x14,1),(ARMY+0x1c,1),
             (ARMY+0x34,PERSON),(ARMY+0x60,PERSON),(PERSON+0x54,100),(TOWN+0x50654,ARMY)]:w(u,a,v)
 for i,(state,kind,origin,target) in enumerate(records):
  node=NODES+i*0x200
  for off,v in [(0,node+0x200 if i+1<len(records) else HEAD),(4,node-0x200 if i else HEAD),
                (8,state),(12,kind),(20,origin),(24,target),(8+0x124,123456)]:w(u,node+off,v)
 return u

# Civilian visit with a live hostile garrison.
u=fixture();w(u,TOWN+4,40);w(u,TOWN+8,8);w(u,TOWN+0x50654,0);w(u,TOWN+0x10,1)
w(u,ARMY+0x18,3);defender=0x11c0000;slot=TOWN+0x50654+40;w(u,slot,defender);w(u,defender,8)
actorlist=0x11d0000;head=0x11d1000;node=0x11d2000
w(u,WORLD+0x3d4,head);w(u,head,node);w(u,head+4,node)
w(u,node,head);w(u,node+4,head);w(u,node+8,ACTOR);w(u,WORLD+0x3d8,1)
w(u,WORLD+0xac,ACTOR);w(u,WORLD+0x84,ACTOR);w(u,ARMY+0x10,ACTOR)
w(u,ACTOR,0x4619e8);w(u,ACTOR+4,WORLD)
w(u,ARMY+4,TOWN);w(u,PERSON+0x58,100)
def freeing(u,a,n,d):
 assert a!=0x4382e0, "civilian visit expelled a defender"
 if a==0x4500e6:ret(u)
 # Actor graphic deletion is an external destructor boundary.
 elif a==0x41f260:ret(u,4)
u.hook_add(UC_HOOK_CODE,freeing)
# 421050 -> 4381e0 native placement. No defending unit remains after battle.
assert call(u,manifest['campaign']['attach'],[ACTOR,CITY],WORLD)==1
assert r(u,ARMY+8)==TOWN and r(u,TOWN+0x50654)==ARMY
assert r(u,slot)==defender and r(u,TOWN+0x10)&1==1 and r(u,WORLD+0x84)==CITY
print('PASS defended Caranto civilian arrival')
