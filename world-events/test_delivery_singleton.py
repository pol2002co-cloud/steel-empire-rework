"""Exercise delivery through native detach, world registration and order setter.

Only allocation, map geometry, graphics-heavy actor construction and view switching
are boundary substitutes. 420c50, 421160, 420ac0, 4382e0 and 4200a0 execute intact.
"""
from test_quest_convenience import *
new_checks=0
NATION=0x11b1000;VEHICLE=0x11b2000;WORLDHEAD=0x11e1000;NEWNODE=0x12d0000

def native_fixture(typ,legion,view='city'):
 u=fixture([(2,1,2,10)]);u.mem_map(0,0x1000)
 w(u,TOWN+0x50654,0);w(u,TOWN+0x50650+legion*4,ARMY)
 for a,v in [(ARMY+4,NATION),(NATION+4,1),(ARMY+0x14,legion),(ARMY+0x18,typ),
             (PERSON+0x38,9),(VEHICLE+0x88,12),(WORLD+0x3d4,WORLDHEAD),
             (WORLDHEAD,WORLDHEAD),(WORLDHEAD+4,WORLDHEAD),
             (CITY+0x34,70),(CITY+0x38,80)]:w(u,a,v)
 if typ==1:
  # A real mixed army has one vehicle plus foot support in unmounted seats.
  w(u,ARMY+0x3c,VEHICLE)
 if view=='world':w(u,FRAME,0x461954);w(u,FRAME+0x50,WORLD)
 elif view=='other-city':w(u,FRAME+0x50,DEST)
 events=[]
 def boundary(u,a,n,d):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a==0x450452:
   size=r(u,sp+4);assert size in [0xfc4,12]
   u.reg_write(UC_X86_REG_EAX,ACTOR if size==0xfc4 else NEWNODE);ret(u)
  elif a==0x421420:events.append('geometry');ret(u,4)
  elif a==0x41f280:
   assert [r(u,sp+4),r(u,sp+8)]==[WORLD,ARMY]
   for off,value in [(0,0x4619e8),(4,WORLD),(0x808,ARMY),
                     (0x34,r(u,ARMY+0x2c)),(0x38,r(u,ARMY+0x30))]:w(u,ACTOR+off,value)
   w(u,ARMY+0x10,ACTOR);u.reg_write(UC_X86_REG_EAX,ACTOR);events.append('construct');ret(u,12)
  elif a==0x44aea0:
   assert r(u,ACTOR+0x50)==DACTOR
   events.append('world-view');ret(u)
 u.hook_add(UC_HOOK_CODE,boundary)
 return u,events

for typ in [0,1,2,3]:
 for legion in range(1,10):
  for view in ['city','world','other-city']:
   u,events=native_fixture(typ,legion,view)
   seen,messages=ui(u,[0])
   call(u,'offer',[FRAME,NODES+8,TOWN])
   assert len(seen)==1 and r(u,QUEUE)==MAGIC and r(u,QUEUE+8)==legion
   # Native registration receives a complete initialized world list and nation.
   assert call(u,'process',[FRAME])==1
   assert events==['geometry','construct','world-view']
   assert len(messages)==1 # initial confirmation speech only; no failure notice
   assert r(u,QUEUE)==0 and r(u,ARMY+8)==0
   assert r(u,TOWN+0x50650+legion*4)==0
   assert r(u,WORLD+0xac)==ACTOR and r(u,WORLD+0x80+legion*4)==ACTOR
   assert r(u,WORLD+0x80)==ACTOR and r(u,WORLD+0x3d8)==1
   assert r(u,NEWNODE+8)==ACTOR and r(u,WORLDHEAD)==NEWNODE
   assert r(u,ACTOR+0x50)==DACTOR
   assert [r(u,ARMY+o) for o in [0x55a4,0x55a8,0x55ac]]==[70,80,20]
   assert call(u,'process',[FRAME])==0
   new_checks+=1

# One eligible legion among ineligible stationed legions is still automatic.
u,events=native_fixture(0,5)
bad=0x11c0000;w(u,TOWN+0x50654,bad);w(u,bad,1);w(u,bad+8,TOWN);w(u,bad+0x14,1)
seen,msg=ui(u,[0]);call(u,'offer',[FRAME,NODES+8,TOWN])
assert len(seen)==1 and r(u,QUEUE+8)==5
assert call(u,'process',[FRAME])==1 and r(u,TOWN+0x50654)==bad
new_checks+=1

# Two eligible legions retain explicit choice and cancellation.
for answer in [0,1,-1]:
 u,events=native_fixture(0,5)
 other=0x11c0000
 for a,v in [(TOWN+0x50654,other),(other,1),(other+8,TOWN),(other+0x14,1),
             (other+0x1c,1),(other+0x34,PERSON)]:w(u,a,v)
 seen,msg=ui(u,[0,answer]);call(u,'offer',[FRAME,NODES+8,TOWN])
 assert len(seen)==2 and seen[1]==['제1군단 출발','제5군단 출발']
 assert r(u,QUEUE)==(0 if answer<0 else MAGIC)
 if answer>=0:assert r(u,QUEUE+8)==[1,5][answer]
 new_checks+=1

# Both city and world toolbar dispatch consume a pending order once.
for view in ['city','world']:
 u,events=native_fixture(2,9,view);ui(u,[])
 for i,v in enumerate([MAGIC,10,9,2]):w(u,QUEUE+4*i,v)
 toolbar=0x11f0000;w(u,toolbar+0x18,FRAME);u.reg_write(UC_X86_REG_ESI,toolbar)
 u.emu_start(0x40a45b,0x40a461,count=300000)
 assert r(u,QUEUE)==0 and r(u,ACTOR+0x50)==DACTOR and events[-1]=='world-view'
 assert u.reg_read(UC_X86_REG_ESP)==0x13f0000
 new_checks+=1

# Differential reproduction: old offer waits for another chooser despite the
# affirmative travel selection; old process rejects the world-view parent.
old_meta=json.loads((ROOT/'delivery-v098-manifest.json').read_text(encoding='utf-8'))
old_image=pefile.PE(str(ROOT/'SteelEmpire-v098.exe')).get_memory_mapped_image()
u=fixture([(2,1,2,10)]);u.mem_write(0x400000,old_image)
seen,msg=ui(u,[0,-1],old_meta['event_journal']);call(u,old_meta['quest_convenience']['offer'],[FRAME,NODES+8,TOWN])
assert len(seen)==2 and r(u,QUEUE)==0
u=fixture([(2,1,2,10)]);u.mem_write(0x400000,old_image)
w(u,0x48c3d8,WORLD);w(u,0x48d394,MAN);w(u,FRAME,0x461954);w(u,FRAME+0x50,WORLD)
for i,v in enumerate([MAGIC,10,1,2]):w(u,QUEUE+4*i,v)
seen,msg=ui(u,[],old_meta['event_journal']);call(u,old_meta['quest_convenience']['process'],[FRAME])
assert r(u,QUEUE)==0 and r(u,ARMY+8)==TOWN and len(msg)==1
new_checks+=2
print('PASS delivery singleton:',new_checks,'cases; all 9 legion IDs, 4 army types including civilians, city/world/other-city frames; real native detach, world registration and order setter; baseline differential reproduced')
