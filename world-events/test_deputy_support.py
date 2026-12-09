from test_patch import *

for site,actor_reg in ((0x43d944,UC_X86_REG_ECX),(0x43f57c,UC_X86_REG_ESI)):
 for kind,job,role,alive,expected in ((1,8,2,1,(5,10,40)),(1,11,2,1,(5,10,30)),(1,8,0,1,(1,2,40)),(1,8,2,0,(1,2,30)),(0,8,2,1,(5,10,30)),(0,13,2,1,(5,10,30)),(2,4,2,1,(5,10,30)),(3,13,2,1,(5,10,30)),(1,13,0,1,(1,2,30))):
  u=setup();actor,army,deputy,stock=(0x1000000+i*0x1000 for i in range(4))
  for a,v in ((actor+8,army),(actor+0x38,role),(actor+0x3c,1),(actor+0x40,2),(actor+0x6c,30),(army,1),(army+0x18,kind),(army+0x38,deputy),(deputy+0x38,job),(deputy+0x54,alive),(deputy+0x7c,4),(deputy+0x80,8)):
   w(u,a,v)
  u.reg_write(actor_reg,actor);u.reg_write(UC_X86_REG_EAX,stock)
  u.emu_start(site,site+9,count=3000)
  assert tuple(r(u,actor+i) for i in (0x3c,0x40,0x6c))==expected
  assert r(u,deputy+0x7c)==4 and r(u,deputy+0x80)==8
print('PASS deputy support: both native hooks, eligibility, mask merge, science bonus, and unchanged character data')
for job,alive,base in ((13,1,0),(13,1,10),(13,1,18),(13,0,10),(8,1,10)):
 u=setup();board,army,deputy=[0x1010000+i*0x1000 for i in range(3)]
 for a,v in [(board+0x4c,army),(army,1),(army+0x38,deputy),(deputy+0x38,job),(deputy+0x54,alive)]:w(u,a,v)
 u.reg_write(UC_X86_REG_ESI,board);u.reg_write(UC_X86_REG_EDI,base)
 wins=0
 for roll in range(100):
  u.reg_write(UC_X86_REG_EDX,roll);u.emu_start(0x43c200,0x43c205,count=35)
  wins+=roll<=u.reg_read(UC_X86_REG_EAX)
 assert wins==(min(95,base*5+16) if job==13 and alive else base*5+1)
print("PASS dancer charm probabilities")
