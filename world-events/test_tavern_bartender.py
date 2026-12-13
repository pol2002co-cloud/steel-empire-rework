"""Run the native tavern entry, bartender dispatch and current-order rows.

Confirmation UI, heap and drawing are stubbed. Native role selection, order
enumeration, town lookup, formatting dispatch and controller handoff are real.
"""
from test_patch import *
from unicorn import UcError

UI, ACTOR, CITY, LORD, HEAD, NPC = [0x1000000+i*0x1000 for i in range(6)]
WORLD, OWNER, QUEST, LIST, CTRL, ROW, STOP = [0x1100000+i*0x1000 for i in range(7)]
SP=0x13e0000

def tavern():
 u=setup()
 u.mem_map(0,4096)  # Win32 exception chain at fs:0. Catch other null accesses below.
 from unicorn import UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE
 def null(u,kind,a,size,value,data):
  if a!=0:raise AssertionError(('null field',hex(a),'instruction',hex(u.reg_read(UC_X86_REG_EIP))))
 u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,null,begin=0,end=4095)
 u.trace=[]
 for a,v in [(UI+0x50,CITY),(CITY+4,1),(CITY+0xa0,LORD),(CITY+0x50a4c,OWNER),(OWNER,OWNER),
             (LORD,14),(LORD+0x10,1),(LORD+0xa4,555),(UI+0xac,HEAD),(HEAD,HEAD),(HEAD+4,HEAD),
             (UI+0x7c,NPC),(NPC+0xa8,1234),(0x46e5d8,42000),(0x48cc1c,CTRL),
        (0x48d394,LIST),(LIST+4,LIST+512),(LIST+512,LIST+512),(LIST+516,LIST+512),
             (0x48c3d8,WORLD),(WORLD+0x23c,ACTOR),(ACTOR+0x7c,CITY)]:
  w(u,a,v)
 u.answer=6;u.alloc=True
 def stub(u,a,size,data):
  sp=u.reg_read(UC_X86_REG_ESP)
  def back(v,n=0):
   u.reg_write(UC_X86_REG_EAX,v);ret(u,n)
  if a==0x442a20:
   u.trace.append(('dialog',r(u,sp+12)))
   assert r(u,sp+4)==0x46d984 and r(u,sp+8)==4
   back(u.answer,12)
  elif a==0x450452:
   u.last_alloc=r(u,sp+4)
   back(ROW if u.alloc else 0)
  elif a==0x42d880:
   assert r(u,sp+4)==CITY and r(u,sp+8)==1
   back(ROW,8)
  elif a==0x4438f0:
   assert r(u,sp+4)==ROW and u.reg_read(UC_X86_REG_ECX)==CTRL
   u.trace.append('list');back(1,4)
  elif a in (0x40e760,0x40e790):back(1,4)
  elif a==0x406000:
   assert r(u,sp+8)!=0,'missing quest format'
   u.trace.append('format');back(1)
  elif a==0x4466e0:back(3)
  elif a==0x448f00:u.trace.append(r(u,sp+4));back(1,4)
 for pc in (0x442a20,0x450452,0x42d880,0x4438f0,0x40e760,0x40e790,0x406000,0x4466e0,0x448f00):
  u.hook_add(UC_HOOK_CODE,stub,begin=pc,end=pc)
 return u

def run(u,start,end,*args,reg=UI):
 w(u,SP,STOP)
 for i,arg in enumerate(args):w(u,SP+4*(i+1),arg)
 u.reg_write(UC_X86_REG_ESP,SP);u.reg_write(UC_X86_REG_ECX,reg)
 u.reg_write(UC_X86_REG_ESI,UI)
 try:u.emu_start(start,end,count=100000)
 except UcError as err:raise AssertionError((hex(u.reg_read(UC_X86_REG_EIP)),str(err)))
 assert u.reg_read(UC_X86_REG_EIP)==end
 assert u.reg_read(UC_X86_REG_ESP)==SP+(4+4*len(args) if end==STOP else 0)

def entry():
 u=tavern()
 w(u,ROW+0x4f0,1)
 run(u,0x42ba66,0x42ba6b)
 assert u.last_alloc==0x4f4 and not r(u,ROW+0x4f0)
 run(u,0x42bbee,0x42bc22)
 p=r(u,UI+0xa0)
 assert p and p!=LORD and r(u,p)==14 and r(u,p+0xa4)==42000 and r(u,LORD+0xa4)==555
 assert not r(u,0x46e5d8)
 run(u,0x42bf08,0x42bf28)
 assert r(u,0x46e5d8)==42000
 u=tavern();w(u,LORD+0x10,0)
 run(u,0x42bbee,0x42bc22)
 assert r(u,UI+0xa0)==LORD

def clicks():
 u=tavern()
 w(u,HEAD+0x4f0,1)
 run(u,0x42c140,STOP,0x3f5,1,ACTOR)
 assert not u.trace and r(u,HEAD+0x4f0)==1
 w(u,HEAD+0x4f0,0)
 for answer in (7,6)*16:
  u.answer=answer;u.trace=[]
  run(u,0x42c140,STOP,0x3f5,1,ACTOR)
  assert u.trace==[('dialog',1234)]+(['list'] if answer==6 else [])
  assert not r(u,HEAD+0x4f0)
 u.trace=[];w(u,UI+0x7c,0)
 run(u,0x42c140,STOP,0x3f5,1,ACTOR)
 assert u.trace==[('dialog',0),'list']
 u.trace=[]
 for index in (3,4,5,6,7,8,9,0xffffffff):
  w(u,ACTOR+0x30,index);run(u,0x42c140,STOP,0x3f5,1,ACTOR)
 assert not u.trace
 run(u,0x42c140,STOP,0x3f5,1,0)
 assert not u.trace
 w(u,ACTOR+0x30,0);w(u,UI+0x7c,NPC);u.alloc=False
 run(u,0x42c140,STOP,0x3f5,1,ACTOR)
 assert u.trace==[('dialog',1234)]
 u.alloc=True
 for p in (LIST+4,0x48cc1c,0x48d394):
  u.trace=[];old=r(u,p);w(u,p,0)
  run(u,0x42c140,STOP,0x3f5,1,ACTOR)
  assert u.trace==[('dialog',1234)] and not r(u,HEAD+0x4f0)
  w(u,p,old)

def orders(records=()):
    u=tavern()
    head=LIST+512
    nodes=[0x1200000+i*512 for i in range(len(records))]
    chain=[head]+nodes+[head]
    w(u,head,chain[1]);w(u,head+4,chain[-2]);w(u,LIST+8,len(records))
    for i,(addr,q) in enumerate(zip(nodes,records)):
        assert len(q)==300
        w(u,addr,chain[i+2]);w(u,addr+4,chain[i]);u.mem_write(addr+8,q)
    ids=sorted({v for q in records for v in struct.unpack_from('<II',q,12)})
    for i,ident in enumerate(ids):
        a=0x1280000+i*0x300;t=a+0x100
        w(u,WORLD+0x23c+4*i,a);w(u,a+0x7c,t)
        w(u,t+4,ident);w(u,t+0xa0,LORD);u.mem_write(t+20,b'Town\0')
    u.mem_write(LORD+24,b'Owner\0')
    w(u,SP+0x15c,LIST);u.reg_write(UC_X86_REG_EDI,ROW)
    run(u,0x44923b,0x449287)
    active=[a+8 for s in (1,2,3) for a in nodes if r(u,a+8)==s]
    assert u.trace==active,(u.trace,active)
    for addr in active:
        u.trace=[]
        run(u,0x448900,STOP,addr,reg=ROW)
        assert r(u,ROW+0x2c)==addr and 'format' in u.trace,(u.trace,addr)
    assert all(bytes(u.mem_read(a+8,300))==q for a,q in zip(nodes,records))
    return len(active)

def mixed():
    assert orders([struct.pack('<7I',status,1,2,1,2,0,82).ljust(300,b'\0')
                   for status in (0,2,1,3,1)])==4

def row():
 for origin,dest,lord,kind,group in ((1,1,LORD,0,2),(1,1,0,0,2),(77,1,LORD,0,2),(1,77,LORD,0,2),(1,1,LORD,0,6),(1,1,LORD,1,19)):
  u=tavern()
  w(u,CITY+0xa0,lord)
  u.mem_write(LORD+24,b'Owner\0');u.mem_write(CITY+20,b'Forum\0')
  u.mem_write(QUEST,struct.pack('<7I',2,kind,group,origin,dest,15,82))
  before=bytes(u.mem_read(QUEST,300))
  run(u,0x448900,STOP,QUEST,reg=ROW)
  assert r(u,ROW+0x2c)==QUEST and bytes(u.mem_read(QUEST,300))==before
  if not u.trace:assert r(u,ROW+0x34) and r(u,ROW+0x234) and r(u,ROW+0x254)
  if origin==dest==1 and lord and group!=6:assert u.trace==['format']

if __name__=='__main__':
 errors=[]
 for fn in (entry,clicks,row,orders,mixed):
  try:fn();print('PASS',fn.__name__)
  except AssertionError as e:print('FAIL',fn.__name__,str(e));errors.append(fn.__name__)
 assert not errors,errors
