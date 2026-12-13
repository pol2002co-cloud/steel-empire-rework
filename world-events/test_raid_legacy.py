"""Execute the compiled late-game progression and native enemy formation builders."""
from test_ruin_guardian_actions import guardian_fixture, call, HERO, ARMY, r, w, people, machines, board
import json
from pathlib import Path
exports=json.loads(Path(__file__).with_name("manifest.json").read_text("utf8"))["world_events"]["exports"]
for kind in (1,3):
 for job in range(1,14):
  u=guardian_fixture()
  for offset,value in ((0,62),(4,0),(8,kind),(0x38,3),(0x48,99),(0x54,150),(0x58,360),(0x5c,72),(0x60,1200),(0x64,12),(0x6c,96),(0x70,108)):
   w(u,HERO+offset,value)
  row=0x1280000+(job-1)*0x4e4;w(u,row+0x50,100)
  apply=int(exports["we_legacy_apply"],16)
  w(u,HERO+0xb4,6);assert not call(u,apply,HERO,job);w(u,HERO+0xb4,0)
  assert call(u,apply,HERO,job) and not call(u,apply,HERO,job)
  assert r(u,HERO)==(job if kind==1 else 62) and r(u,HERO+0x38)==job
  assert [r(u,HERO+off) for off in (0x48,0x4c,0x50,0x54,0x58,0x5c,0x60,0x64,0x6c,0x70)]==[1,0,100,130,130,6,4,2,8,9]
  assert r(u,HERO+0x44)&(1<<job)
# Independent expected rosters: faction, army class, lead model, support and foot.
from collections import Counter
profiles=(
 (21,12,1,18,[18],[]),(22,12,1,20,[20],[]),(23,12,1,16,[16,13,13],[(7,40)]*6),
 (24,15,1,11,[11],[(2,8)]*2),(25,14,1,10,[10,6,6],[(2,10)]*2),
 (26,16,1,14,[14,11,11],[(3,25)]*4),(27,20,1,13,[13,7,7],[(4,42)]*3),
 (28,18,2,24,[24,23,23,2,2],[]),
)
for profile,faction,kind,lead,ids,foot in profiles:
 for level in (6,99):
  u=guardian_fixture();assert call(u,"battle",ARMY,profile*256+level)
  a=r(u,u.frames[0]+0x50);ps=people(u,a);ms=machines(u,a)
  assert all(r(u,p+0x48)==level for p in ps)
  assert r(u,a)==faction and r(u,a+0x18)==kind and Counter(r(u,m+4) for m in ms)==Counter(ids)
  assert r(u,a+0x1c)==len(ps)==len(ms)+len(foot)
  assert all(r(u,r(u,m+0x8c)+0x38)==(9 if kind==2 else 10) for m in ms)
  assert r(u,next(m for m in ms if r(u,m+0x8c)==r(u,a+0x34))+4)==lead
  assert Counter((r(u,p+0x38),weapon) for p,weapon in u.guard_equips)==Counter(foot)
  models=[(pc,rec) for pc,owner,rec,obj in board(u,u.frames[0]) if owner==a]
  assert len(models)==len(ids)+len(foot),(profile,models)
  assert sum(pc==0x4408e0 for pc,_ in models)==int(profile in (21,22))
  if profile==23:
   special=next(m for m in ms if r(u,m+4)==16)
   assert r(u,special+0x54)==9200
   assert bytes(u.mem_read(special+12,32)).split(b"\0")[0].decode("cp949")=="일식의 파수기"
for code in (20*256+55,41*256+45,28*256,24*256+100):
 u=guardian_fixture();assert not call(u,"battle",ARMY,code) and not u.frames
print("PASS prestige and 16 native raid deployments, crew, weapons, faction and level boundaries")

from ruin_guardians import RAIDS
for raid in RAIDS[8:]:
 u=guardian_fixture()
 assert call(u,"battle",ARMY,raid.profile*256+60)
 enemy=r(u,u.frames[0]+0x50)
 assert Counter(r(u,m+4) for m in machines(u,enemy))==Counter(raid.machines)
 assert len(people(u,enemy))==len(raid.machines)+len(raid.foot)
 if raid.profile<=31:
  lead=next(m for m in machines(u,enemy) if r(u,m+0x8c)==r(u,enemy+0x34))
  assert r(u,lead+0x54)==(7500,8500,18000)[raid.profile-29]
print("PASS 12 frontier deployments")
