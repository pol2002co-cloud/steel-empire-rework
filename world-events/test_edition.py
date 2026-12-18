from test_command import *

from terrain import routes
def exercise_raid():
 u=ready();s=state(u);rows(u)
 f=army(7)
 for addr,v in [(f,12),(f+4,tp(63)),(f+0x34,0)]:w(u,addr,v)
 for k in range(81):
  p=0x1405000+k*0x500

  for addr,v in [(f+0x60+k*4,p),(p,7),(p+4,0),(p+8,1),(p+0x38,7),(p+0x48,k+1),(p+0x54,100)]:w(u,addr,v)
 # Even 81 soldiers have one roll. A second "win" cannot retry a miss.
 w(u,s+8,58)
 invoke(u,'we_raid_contact',army(1),f);invoke(u,'we_raid_win',f)
 assert r(u,s+8)==15681305 and not r(u,s+2372)
 w(u,s+8,106);invoke(u,'we_raid_win',f)
 assert r(u,s+8)==106 and not r(u,s+2372)
 invoke(u,'we_raid_contact',army(1),f);invoke(u,'we_raid_win',f)
 assert list(u.mem_read(s+2372,2))==[7,81]
 assert r(u,s+8)==27610604 and not any(u.mem_read(s+2416,160))
 # Existing saves can have 81 in each stockade. Test individual and bulk release.
 u.mem_write(s+2416,bytes(x for i in range(80,0,-1) for x in (7,i)))
 cmd(u,2,4,0,0,1)
 assert list(u.mem_read(s+2372,2))==[7,80] and not any(u.mem_read(s+2416+158,2))
 cmd(u,2,4,1,0)
 assert list(u.mem_read(s+2372,2))==[7,80]
 cmd(u,2,4,1,1)
 assert not r(u,s+2372) and not any(u.mem_read(s+2416,160))
 print('PASS 5% per encounter, top soldier, no reroll, existing 81 and release')
exercise_raid()
u=ready(heroes=0,generics=0);s=state(u);rows(u);w(u,CASH[0],1000000);w(u,HOURS,9000)
assert invoke(u,'we_officer_hire',tp(1),0)
p=r(u,r(u,MASTERS)+8)
for j in range(4):w(u,p+0xb4+0x10c*j,0)
cmd(u,2,1,0,0)
assert r(u,tp(1)+0x50a50)==1
cmd(u,2,1,0,1)
assert r(u,tp(1)+0x50a50)==0 and r(u,MASTERS)==MASTERS and r(u,s+3408)&1
assert not invoke(u,'we_officer_hire',tp(1),0)
print('PASS dismissal cancel, unlink, rehire block')
u=ready();s=state(u);w(u,s+1040,1);w(u,s+816,2)
w(u,tp(25)+8,3);w(u,tp(25)+0x10,0x40);w(u,s+1308,r(u,HOURS)//24)
invoke(u,'we_tick',PARENT);enemy=r(u,s+1304)
shift(u,7);invoke(u,'we_tick',PARENT)
assert r(u,s+1312)==25 and r(u,tp(25)+8)==[12,14,15,16,18,20][enemy-1] and r(u,tp(25)+0x10)==65
cmd(u,3,0,-1)
w(u,s+392,1);w(u,s+976,1);w(u,s+SAVE_BYTES+28,1)
w(u,G+81*4,3);invoke(u,'we_test_progress')
assert r(u,tp(25)+8)==3 and r(u,tp(25)+0x10)==64 and not r(u,s+1312),(values(u,s+1304,3),r(u,s+968),r(u,tp(25)+8))
print('PASS city ownership and original flag restoration')
for type_,kind,choice,offset,db,fee,where in [(1,7,3,0x50a28,0x4880e4,0x40,0x250),(2,12,3,0x50a28,0x4880e4,0x40,0x250),(3,13,3,0x50a1c,0x4883d0,0x60,0x7dc),(4,15,1,0x50a10,0x4880ec,0x7c,0x250)]:
 u=ready();s=state(u);t=tp(1)
 b=0x13a0000;h=b+0x2000;m=h+0x300;row=m+0x40
 w(u,PARENT+0x50,t);w(u,CASH[0],20000)
 for a,v in [(b+4,t),(b+8,1),(b+12,kind),(b+0x38,1),(t+offset,h),(h,h+16),(h+16,h),(h+24,1),(t+0x50a88,h+48),(h+48,h+64),(h+64,h+48),(h+72,b),(db,m),(m,1),(m+4,row),(row,1),(row+0x24,type_-1),(row+fee,1000),(row+fee+4,4)]:w(u,a,v)
 u.mem_write(row+4,b'Test\0')
 u.data['answers']=[choice,0,1];u.data['default_answer']=-1
 assert invoke(u,'we_building_services',PARENT,b)
 assert list(u.mem_read(s+3416,4))==[type_,1,5,0],(type_,u.data['selections'][-4:])
 shift(u,1);invoke(u,'we_tick',PARENT)
 assert r(u,b+where)==1 and r(u,CASH[0])==19000,(type_,r(u,b+where),r(u,CASH[0]),list(u.mem_read(s+3416,4)))
 shift(u,1);invoke(u,'we_tick',PARENT)
 assert r(u,CASH[0])==19000 and list(u.mem_read(s+3416,4))==[type_,1,4,6]
 u.data['answers']=[4,0,1];invoke(u,'we_building_services',PARENT,b)
 assert not any(u.mem_read(s+3416,40)) and r(u,b+where)==1
 print('PASS original order, busy day, cancel',type_)
print('PASS terrain routes',len(list(routes())))
# Insufficient funds, locked catalogs and occupied facilities must not create free items.
for reason in ('cash','locked','building'):
 u=ready();s=state(u);t=tp(1)
 b=0x13a0000;h=b+0x2000;m=h+0x300;row=m+0x40
 for a,v in [(b+4,t),(b+8,1),(b+12,7),(b+0x38,1),(t+0x50a28,h),(h,h+16),(h+16,h),(h+24,1),(t+0x50a88,h+48),(h+48,h+64),(h+64,h+48),(h+72,b),(0x4880e4,m),(m,1),(m+4,row),(row,1),(row+0x24,0),(row+0x40,1000),(row+0x44,4)]:w(u,a,v)
 w(u,CASH[0],999 if reason=='cash' else 20000)
 if reason=='building':w(u,b+8,0)
 if reason=='locked':w(u,h,h)
 before=r(u,CASH[0]);u.mem_write(s+3416,bytes([1,1,1,0]))
 shift(u,1);invoke(u,'we_tick',PARENT)
 assert r(u,CASH[0])==before and not r(u,b+0x250) and list(u.mem_read(s+3416,4))==[1,1,1,4 if reason=='cash' else 7]
 w(u,h,h+16);w(u,b+8,1);w(u,CASH[0],1000);shift(u,1);invoke(u,'we_tick',PARENT)
 assert r(u,b+0x250)==1 and not r(u,CASH[0]) and not r(u,s+3416)
 print('PASS no premature charge, retry after',reason)
# Neither active staff nor protected story companions may be removed.
u=ready(heroes=1,generics=0);s=state(u);p=u.exp_heroes[0];rows(u)
for x in (14,150):
 w(u,p,x);cmd(u,2,1);assert r(u,tp(1)+0x50a50)==1
w(u,p,256);w(u,tp(1)+0xa0+19*4,p)
cmd(u,2,1);assert r(u,tp(1)+0x50a50)==1
print('PASS protected staff, protagonist and campaign roster')
