from test_command import *
def safe(u):
 w(u,CASH[0],3000000);w(u,tp(25)+8,3);w(u,tp(25)+0x10,0)
 station(u,army(1),25);w(u,PARENT+0x50,tp(25))
u=ready();s=state(u);rows(u)
cmd(u,0,0,0)
for j in range(3):cmd(u,0,2,1,0)
assert bytes(u.mem_read(s+2360,6))==bytes([2,1]*3)
cmd(u,0,2)
cmd(u,0,3,2,1)
assert bytes(u.mem_read(s+2360,6))==bytes([2,1,2,1,0,0])
for job in (2,2,0):
 shift(u,7);invoke(u,'we_tick',PARENT)
 assert r(u,s+1284)==job
print('PASS four training orders, full queue, cancellation and rollover')
u=ready();s=state(u);w(u,s+12,7)
cmd(u,1,0,0);cmd(u,1,2,1,1)
assert r(u,s+1296)==1 and bytes(u.mem_read(s+2366,2))==bytes([2,5])
shift(u,1);invoke(u,'we_tick',PARENT)
assert r(u,s+328)==1 and r(u,s+1296)==2 and r(u,s+1300)==5
paid=r(u,CASH[0]);cmd(u,1,1)
assert not r(u,s+1296) and r(u,s+328)==1 and r(u,CASH[0])==paid
print('PASS mixed model factory queue and paid production')
u=ready();s=state(u);safe(u);orders(u,1,0)
base=s+1336+25*16;before=r(u,CASH[0])
orders(u,1,2,4,4,1,3,3,0,0,1,4,3)
assert not r(u,base) and r(u,CASH[0])==before
orders(u,1,2,4,4,1,3,3,0,0,1,4,0)
assert bytes(u.mem_read(base,16))==bytes([0x72]+[0x77]*14+[7])
assert r(u,CASH[0])==before-100000 and u.mem_read(s+1208+25,1)[0]==4
print('PASS town-specific guard 31 jobs and no cost on cancellation')
u=ready();s=state(u);rows(u);safe(u)
f=army(7);p=0x13a0000
for addr,v in [(f,12),(f+4,tp(63)),(f+0x60,p),(p,7),(p+4,0),(p+8,1),(p+0x38,7),(p+0x48,61),(p+0x54,500)]:w(u,addr,v)
invoke(u,'we_raid_contact',army(1),f)
assert not r(u,s+2372)
w(u,s+8,106)
invoke(u,'we_raid_win',f)
assert bytes(u.mem_read(s+2372,2))==bytes([7,61])
before=r(u,CASH[0]);cmd(u,2,4,0,0,2);assert r(u,CASH[0])==before
cmd(u,2,4,0,0,0)
assert not r(u,s+2372) and r(u,CASH[0])==before-122000
p=r(u,r(u,WAITING+4)+8)
assert r(u,p+0x38)==7 and r(u,p+0x48)==61 and r(u,p+8)==1
print('PASS ordinary captive from real encounter, defer and hire once')
def road(march):
 u=ready();s=state(u);rows(u);safe(u)
 ui=0x13b0000;cam=ui+0x400;event=cam+0x400;ac=0x1381000;a=army(1)
 w(u,HOURS,147*24)
 for addr,v in [(ui,0x461954),(ui+12,640),(ui+16,480),(ui+0x38,cam),(s+460,254),(ap(25)+0x34,4),(ap(25)+0x38,3),(ap(26)+0x34,10),(ap(26)+0x38,3),(event,231),(event+4,76),(event+0x14,2),
 (tp(25)+0x50654,0),(WORLD+0xac,ac),(ac+0x808,a),(ac+0x34,7),(ac+0x38,3),(a+0x10,ac),(a+8,0)]:w(u,addr,v)
 if march:
  for addr,v in [(s+1304,1),(s+968,25),(s+972,151),(s+816,1),(ap(63)+0x34,10),(ap(63)+0x38,3),(event,233),(event+4,83)]:w(u,addr,v)
 u.data['answers']=[0];u.data['default_answer']=-1
 assert invoke(u,'we_party_pick',ui,event) and not u.data['answers'],u.data['selections'][-2:]
 assert u.data['battles'][-1][0]==a and r(u,s+392) and r(u,s+(976 if march else 468))
 assert not r(u,a+8) and r(u,a+0x10)==ac
road(0);road(1)
print('PASS mobile army versus passing company and invasion column')
u=ready();s=state(u);out=0x13af000
w(u,B+0x4c,A);w(u,B+0x50,FOE)
for j,model in enumerate([0x46320c,0x463268,0x463298]):
 for off,val in [(0,model),(4,B),(8,FOE),(0x34,1),(0x138,1),(0x54,1000)]:w(u,DEST+off,val)
 w(u,B+0x36c+4*23,DEST)
 assert invoke(u,'we_pin',B,DEST)==1
 assert not invoke(u,'we_priority',B,out,1,4)
 assert not invoke(u,'we_priority',B,out,0,0)
 assert invoke(u,'we_priority',B,out,0,4)==out
 assert r(u,out)==2 and r(u,out+4)==5
 assert invoke(u,'we_pin',B,DEST)==2
 assert not invoke(u,'we_priority',B,out,0,4)
 assert invoke(u,'we_pin',B,DEST)==1
 w(u,DEST+0x138,0)
 assert not invoke(u,'we_priority',B,out,0,4)
print("PASS manual priority three target types, cancellation, enemy exclusion, defeated target")
from test_ruin_guardian_actions import guardian_fixture,call,people
from test_world_event_actions import TOWN
import json
from pathlib import Path
pc=int(json.loads(Path('manifest.json').read_text('utf8'))['world_events']['exports']['custom_guard'],16)
u=guardian_fixture()
draft=0x13c0000
u.mem_write(draft,bytes([0x21,0x43,0x65,7]+[0]*12))
a=call(u,pc,TOWN,draft,60)
assert a and len(people(u,a))==31
assert r(u,r(u,a+0x34)+0x38)==1
assert set(r(u,p+0x38) for p in people(u,a))==set(range(1,8))
call(u,'destroy',a)
assert a in u.freed and len(set(u.freed))==len(u.freed)
print("PASS 31 custom defenders including seven jobs, equipment and disposal")

for kind in (5,7,8,9,10,11,12):
 u=ready();s=state(u)
 building=0x13aa000;w(u,PARENT+0x50,tp(1));w(u,s+12,7)
 for off,v in ((4,tp(1)),(8,1),(12,kind)):w(u,building+off,v)
 for choice in (0,2,1):
  u.data['answers']=[choice]+([0,0] if choice==1 else [])
  assert invoke(u,'we_building_services',PARENT,building)==int(choice!=0)
  assert not u.data['answers'] and r(u,s+(1288 if kind==5 else 1300))==int(choice==1)
print('PASS barracks and all factory levels, original menu, dismiss and queue')
