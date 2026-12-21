from test_frontier import *

def menu(*args):
 test.data['default_answer']=-1
 test.data['answers']=[4,3,0,4,*args]
 invoke(test,'we_city_services',PARENT)
 assert not test.data['answers'],(test.data['answers'],test.data['selections'][-3:])
def settle(result):
 w(test,G+81*4,result)
 invoke(test,'we_test_progress')
 assert not r(test,ptr+392)

test=ready()
ptr=state(test)
test.data['native_facilities']=False
w(test,G+94*4,0x43504e31)
w(test,G+96*4,3)
w(test,CASH[0],5000000)
menu(0)
assert not r(test,ptr+1040)
w(test,G+96*4,7)
menu(0,0)
assert r(test,ptr+1040)==1 and r(test,CASH[0])==0
station(test,army(1),1)
for i in (0,0,1,2,3,4,5):
 menu(1,*([3] if i>=3 else []),i%3)
 assert r(test,ptr+1048)==i+1,(i,test.data['selections'][-3:])
 settle(1 if len(test.data['battles'])==1 else 3)
assert r(test,ptr+1044)==63 and r(test,ptr+1040)==2 and r(test,CASH[0])==8000000
print('PASS founding constraints, 6 fronts, defeat, final reward')

for k in range(4):
 test=ready()
 ptr=state(test)
 test.data['default_answer']=0
 station(test,army(1),25)
 for d,v in [(340,3+k),(344,25),(348,75)]:w(test,ptr+d,v)
 for result in (1,3):
    test.data['answers']=[4,0,0]
    invoke(test,'we_city_services',PARENT)
    assert r(test,ptr+1056)==1,test.data['selections'][-4:]
    settle(result)
    if result==1:assert not r(test,ptr+1064+4*k) and not r(test,ptr+1056)
 assert r(test,ptr+1064+4*k)==1 and not r(test,ptr+340)
 w(test,PARENT+0x50,tp(25))
 im=0x142f000
 w(test,0x4880ec,im);w(test,im,87);w(test,im+4,im+8)
 w(test,im+8+(83+k)*0x10c,84+k)
 for j in range(80):w(test,army(1)+0x1a4+j*0x10c,1)
 menu(2,k)
 assert r(test,ptr+1064+4*k)==1
 w(test,army(1)+0x1a4,0)
 menu(2,k)
 assert r(test,army(1)+0x1a4)==84+k and not r(test,ptr+1064+4*k)
print('PASS raid waves, failed retry, four unique drops, full inventory')

test=ready()
ptr=state(test)
test.mem_map(CM,0x60000)
w(test,0x4880e8,CM);w(test,CM,277);w(test,CM+4,ROWS)
test.mem_write(ROWS,bytes(loader.mem_read(ROWS,277*0x4e4)))
ui=0x13aa000
head=ui+0x200
for city in [1,25]:
 w(test,ui+0x50,tp(city))
 w(test,ui+0xac,head);w(test,head,head);w(test,head+4,head)
 test.mem_write(ui+0x88,bytes(24))
 if city==25:w(test,ptr+428,r(test,HOURS)//24+90)
 invoke(test,'we_inn_seat',ui)
 p=r(test,ui+0x90)
 assert p and (256<=r(test,p)<269 if city==1 else r(test,p)==269)
 wallet=ui+0x500
 w(test,ui+0xa0,wallet);w(test,wallet+0xa4,500000);w(test,CASH[0],0)
 before=r(test,wallet+0xa4)
 test.data['answers']=[0]
 invoke(test,'we_inn_sign',ui,p)
 after=r(test,wallet+0xa4)
 assert after<before and r(test,r(test,r(test,MASTERS+4)+8))==r(test,p)
 invoke(test,'we_inn_sign',ui,p)
 assert r(test,wallet+0xa4)==after and not r(test,CASH[0])
assert r(test,ptr+460)&1
print('PASS tavern seats and contract deduplication')

test=ready()
ptr=state(test)
panel=0x13b0000;mini=panel+0x200
for a,v in [(panel+0x38,mini),(panel+0x14,panel+0x300),(panel+12,640),(panel+16,140),(mini,0x460a6c),(mini+0x28,WORLD),(ap(1)+0x34,20),(ap(1)+0x38,20),(ap(25)+0x34,120),(ap(25)+0x38,60),(ptr+620+24,25),(ptr+1000+24,1),(ptr+652+24,r(test,HOURS)//24+10)]:w(test,a,v)
w(test,HOURS,120*24);w(test,ptr+652+24,130)
w(test,ptr+460,254)  # Only the first company camps at (120,60).
dots=[]
def intercept(v,pc,size,data):
 if pc==0x403f90:
    dots.append(r(v,v.reg_read(UC_X86_REG_ESP)+4));ret(v,24)
 if pc in (0x403a70,0x403a90):ret(v)
test.hook_add(UC_HOOK_CODE,intercept)
invoke(test,'we_route_map',panel)
shift(test,5)
invoke(test,'we_route_map',panel)
assert dots==[55,56,8,9,55,56,33,34],dots
shift(test,5)
invoke(test,'we_tick',PARENT)
assert r(test,ptr+1032)==25 and r(test,ptr+684+24)==22000
assert pump_ex(test)
assert not r(test,ptr+1032) and test.data['art_scenes'][-2:]==[119,47]
print('PASS minimap interpolation and concert scenes')
test=ready()
ptr=state(test)
w(test,ptr+1056,1);w(test,ptr+SAVE_BYTES+28,1)
b=0x1300000
foe=0x12c0000
w(test,b+0x50,foe);w(test,foe+0x55ac,0x57454231)
w(test,b+0x204,0x1280000)
w(test,b+0x200,0x1270000);w(test,0x1270138,1)
for i in range(5):
 actor=0x1280000+i*0x500
 w(test,b+0x36c+4*i,actor);w(test,actor+8,foe);w(test,actor+0x138,1)
orig=values(test,b+0x36c,5)
for early in (True,False):
 test.reg_write(UC_X86_REG_ESI,b)
 test.emu_start(0x43963d,0x439642,count=100000)
 assert values(test,b+0x36c,5)==orig[:3]+[0,0]
 w(test,b+0x1e0,1)
 test.emu_start(0x43c62c,0x43c65f,count=100000)
 assert values(test,b+0x36c,5)==orig[:3]+[0,0]
 if early:
    test.reg_write(UC_X86_REG_ECX,b)
    test.emu_start(0x439680,0x439685,count=100000)
    test.reg_write(UC_X86_REG_ESP,test.reg_read(UC_X86_REG_ESP)+24)
 else:
    w(test,b+0x1e0,2)
    test.emu_start(0x43c62c,0x43c65f,count=100000)
 assert values(test,b+0x36c,5)==orig
print('PASS actual reserve deployment hooks, retreat restoration')

# Render a travelling party in world coordinates on the original 8-bit framebuffer.
test=ready();ptr=state(test)
map_ui=0x13b0000;camera=map_ui+0x400;surface=map_ui+0x800;pixels=0x1200000
for addr,v in [(map_ui,0x461954),(map_ui+12,640),(map_ui+16,480),(map_ui+0x38,camera),(map_ui+0x14,surface),(surface+0x6c,640),(surface+0x50,pixels),(surface+0x5c,639),(surface+0x60,479),(ptr+620,2),(ptr+652,r(test,HOURS)//24+12),(ptr+1000,1),(ap(1)+0x34,2),(ap(2)+0x34,10),(ap(1)+0x38,3),(ap(2)+0x38,3)]:w(test,addr,v)
test.hook_add(UC_HOOK_CODE,intercept)
for town_id,x in [(63,4),(25,7),(26,7)]:
 w(test,ap(town_id)+0x34,x);w(test,ap(town_id)+0x38,6)
w(test,HOURS,120*24);w(test,ptr+652,132);w(test,ptr+460,254)
w(test,G+94*4,0x43504e31);w(test,G+96*4,1)
invoke(test,'we_objectives_draw',map_ui)
assert test.mem_read(pixels+(192-13+3)*640+128+2+4,1)==bytes([114])
def shape(cx,cy):
 return b''.join(test.mem_read(pixels+640*y+cx-28,56) for y in range(cy-20,cy+20))
light=shape(206,248)
from field_sprites import COMPANY_COLOURS
# The hoist is fixed. The fly can be one row lower when it flutters.
assert all(COMPANY_COLOURS[0] in (light[2*56+x],light[3*56+x]) for x in range(8,13))
assert len(light)-light.count(0)>700 and len(set(light))>15
w(test,G+96*4,0);w(test,ptr+460,255)
test.mem_write(pixels,bytes(640*480))
invoke(test,'we_objectives_draw',map_ui)
assert not any(test.mem_read(pixels+176*640,54*640))
print("PASS map flags and roaming markers")
for days,cx,expected in [(0,0,2),(6,0,6),(0,64,4)]:
 test.mem_write(pixels,bytes(640*480))
 shift(test,days);w(test,camera+8,cx)
 invoke(test,'we_objectives_draw',map_ui)
 convoy=shape(expected*32+16,152 if expected==2 else 112)
 assert len(convoy)-convoy.count(0)>700 and len(set(convoy))>15
 if expected==6: original=convoy
 if expected==4: assert original==convoy
w(test,ptr+620,0)
w(test,ptr+620+24,1)
w(test,ptr+1000+24,2)
w(test,ptr+652+24,r(test,HOURS)//24+10)
test.mem_write(pixels,bytes(640*480))
invoke(test,'we_objectives_draw',map_ui)
concert=shape(272,152)
assert len(concert)-concert.count(0)>600 and concert!=convoy and 210 in concert
print('PASS field caravan travel, camera scrolling and concert sprites')

from test_ruin_guardian_actions import guardian_fixture,call,board
from test_world_event_actions import TOWN,ARMY
for outcome in ('loss','retreat','win'):
 u=guardian_fixture()
 a=call(u,'enemy',TOWN,40,60)
 w(u,a,1);w(u,a+8,TOWN);w(u,a+0x14,9)
 w(u,TOWN+0x50654+32,ARMY)
 for i in range(81):
    p=r(u,a+0x60+4*i)
    if p:w(u,p+0x10,9)
 assert call(u,'battle',a,25*256+40)
 b=u.frames[0];enemy=r(u,b+0x50)
 vt=0x13b1000;music=0x13b1100
 models=board(u,b)
 assert len([x for x in models if x[1]==a])==31
 for _,owner,record,p in models:w(u,p,vt)
 w(u,r(u,b+0x200)+0x138,int(outcome!='loss'))
 w(u,r(u,b+0x204)+0x138,int(outcome!='win'))
 w(u,0x476fd8,music);w(u,music,vt);w(u,vt+0xc,0x5fc100)
 w(u,vt+0x14,0x5fc120);w(u,vt,0x5fc140)
 w(u,TOWN+0x509f8,17)
 def virtual(u,pc,size,data):
  if pc==0x5fc100:ret(u)
  elif pc==0x5fc120:ret(u,12)
  elif pc==0x5fc140:ret(u,4)
  elif pc==0x45046d:u.reg_write(UC_X86_REG_EAX,0);ret(u)
 u.hook_add(UC_HOOK_CODE,virtual)
 call(u,0x439680,this=b)
 assert r(u,int(u.actions['result_address'],16))=={'loss':1,'retreat':2,'win':3}[outcome]
 assert enemy in u.freed and a in u.freed and len(u.freed)==len(set(u.freed))
 assert r(u,TOWN+0x509f8)==17 and r(u,TOWN+0x50654+32)==ARMY
print('PASS private militia deployment, original legion 9 intact on all exits')

# A treaty applies only to the corresponding occupied HQ, never an unowned ally.
test=ready();ptr=state(test)
w(test,G+94*4,0x43504e31);w(test,G+96*4,3)
w(test,ptr+1040,1);w(test,ptr+1044,5)
assert invoke(test,'we_guard_post',tp(63))
assert not invoke(test,'we_guard_post',tp(65))
assert not invoke(test,'we_guard_post',tp(66))
w(test,ptr+548,3);w(test,CASH[0],0)
invoke(test,'we_tick',PARENT)
assert r(test,ptr+548)==3 and r(test,CASH[0])==100000
print('PASS occupied HQ treaty and maintenance waiver')
