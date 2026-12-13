"""Hero registry, file round trip and recovery across independent slots."""
from test_hero_council import *
from test_expedition_save import ready_save,save,load
u=ready_save(heroes=0,generics=0)
s=prepare(u);f=army(7)
assert save(u,1)
fight(u,f,66,64)
assert bar(u,64)
assert save(u,0)
for i in range(2):
 load(u,1);assert not bar(u,64) and not roster(u)
 load(u,0);assert bar(u,64) and not roster(u)
cmd(u,2,4,0,0,0);p=roster(u)[64]
for k in range(4):w(u,p+0xb4+0x10c*k,0)
cmd(u,2,1,0,1)
assert not roster(u)
assert save(u,2)
for i in range(2):
 load(u,1);assert not bar(u,64)
 load(u,2);assert not roster(u) and bar(u,64)
 reject(u,64,0x436dab);reject(u,64,0x42bf5d)
 fight(u,f,66,64)
 assert not any(u.mem_read(state(u)+1352,15))
 load(u,0);assert not roster(u) and bar(u,64)
 assert any(u.mem_read(state(u)+1352,3))
print("PASS separate slots with eligible / captive / retired hero; no resurrection or duplicate")
