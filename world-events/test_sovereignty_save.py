"""Stock save expansion plus real partial-siege save / reload path."""
from test_sovereignty import *
from test_expedition_save import ready_save, save, load, SAVE_BYTES

u,s,t,g=fixture(0,ready_save())
w(u,s+716+6*4,1)
cash=r(u,CASH[0])
council(u,0,0);settle_nation(u,3)
assert gates(u,s,6)==1 and owner(u,t)==2
assert save(u,1)
load(u,1);s=state(u)
assert gates(u,s,6)==1
conquer(u,0)
assert owner(u,t)==1 and owner(u,g)==1
assert save(u,0)
assert struct.unpack('<8I',u.files['data']['Steel0.Sav'][-32:])[3]==SAVE_BYTES
for _ in range(2):
 load(u,1);s=state(u)
 assert gates(u,s,6)==1
 assert owner(u,t)==2 and r(u,t+0xa0)==t+0x56700 and owner(u,g)==2
 assert not flags(u,s,0) and r(u,CASH[0])==cash
 load(u,0);s=state(u)
 assert gates(u,s,6)==3
 assert r(u,t+0xa0)==model(14) and owner(u,t)==1 and owner(u,g)==1
 assert flags(u,s,0)&7==7 and r(u,CASH[0])==cash+450000
 assert hook(u,0x435e92,6,UC_X86_REG_EBX,t,UC_X86_REG_EAX)==t+0x56700
invoke(u,'we_world_reset')
assert r(u,t+0xa0)==t+0x56700 and r(u,g+0xa0)==g+0x56700
print('PASS save appendix unchanged / two slots twice / no double credit / resident restored')
