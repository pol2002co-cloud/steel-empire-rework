from test_expedition_native import *
from event_decode import decode_script
from tempfile import TemporaryDirectory
from pathlib import Path
from archive import entries
u=ready()
assert start(u)
home=tp(1)
a=invoke(u,'ex_resolve',home,0)
assert a and r(u,a+0x14)==10
block=bytes(u.mem_read(a,0x55b0))
pak=Path('package/patch104.pak').read_bytes()
with TemporaryDirectory() as tmp:
 for city in ('베브','카란토','사키로'):
  f=city+'.cmp'
  _,flag,off,size,_=next(e for e in entries(pak) if e[0]==f)
  assert not flag
  path=Path(tmp)/f
  path.write_bytes(pak[off:off+size])
  old=decode_script(Path('extracted/patch102.pak')/f)
  new=decode_script(path)
  assert len(old)==len(new)
  changed=[]
  for x,y in zip(old,new):
   if "'', 10" in x['text']:
    assert y['text']==x['text'].replace("'', 10","'', 14")
    changed.append(x['text'].split('(')[0])
   assert x['addr']==y['addr'] and x['end']==y['end']
  assert changed==['SallyTroop','Battle','DestroyTroop']
sp=0x13e0000
for j in range(2):
 for i,v in enumerate([STOP,10 if j==0 else 14,0]): w(u,sp+4*i,v)
 u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(UC_X86_REG_ECX,home)
 u.emu_start(0x437be0,STOP,count=10000)
 assert u.reg_read(UC_X86_REG_EAX)==(0 if not j else home+0x104+13*0x55b0)
 assert bytes(u.mem_read(a,0x55b0))==block
print('PASS old conflict, 3 scripts, separate formation, expedition intact')
u=ready()
s=state(u)
p=HEROES
w(u,p+0x38,5);w(u,p+0x5c,40)
def show(p):
 u.reg_write(UC_X86_REG_EAX,p);u.reg_write(UC_X86_REG_ESP,sp)
 u.emu_start(0x415723,0x45bc37,count=300000)
 assert u.reg_read(UC_X86_REG_EIP)==0x45bc37
 assert u.reg_read(UC_X86_REG_ESP)==sp-8
 return r(u,sp-4)
def combat(owner,job):
 actor=0x1385000
 w(u,actor+8,army(1));w(u,army(1),owner);w(u,p+0x38,job)
 u.reg_write(UC_X86_REG_ECX,actor);w(u,actor+0x15c,p)
 u.reg_write(UC_X86_REG_ESP,sp)
 u.emu_start(0x43d8b0,0x43d929,count=300000)
 assert u.reg_read(UC_X86_REG_EIP)==0x43d929
 return r(u,actor+0x70)
assert show(p)==combat(1,5)==40
w(u,PARENT+0x50,tp(1))
u.data['answers']=[3,2,4,2,0,1,0,3];invoke(u,'we_router',PARENT)
assert (r(u,s+16)>>18)&7==4,(u.data['texts'][-2:],hex(r(u,s+16)))
advance(u,14);assert show(p)==40
advance(u,1);assert r(u,s+16)&65536
for _ in range(3):assert show(p)==combat(1,5)==55 and r(u,p+0x5c)==40
assert combat(2,5)==40 and combat(1,4)==40 and show(p)==40
w(u,GENERICS+0x38,5);w(u,GENERICS+0x5c,45);assert show(GENERICS)==60
print('PASS research day 14/15, preview and combat, no stacking, enemy and other class excluded')

