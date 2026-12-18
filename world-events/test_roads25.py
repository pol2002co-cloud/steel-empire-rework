from test_command import *
from terrain import routes
rs=list(routes())
for march in [False,True]:
 i,j,start,end,seq=rs[8+25-2 if march else 0]
 u=ready();s=state(u);rows(u);w(u,tp(25)+8,3);w(u,tp(25)+0x10,0)
 station(u,army(1),25);w(u,PARENT+0x50,tp(25))
 ui=0x13b0000;cam=ui+0x400;event=cam+0x400;ac=0x1381000;a=army(1)
 w(u,HOURS,147*24)
 mid=seq[len(seq)//2];x,y=mid%240,mid//240
 for addr,v in [(ui,0x461954),(ui+12,640),(ui+16,480),(ui+0x38,cam),(s+460,254),(ap(i)+0x34,start%240),(ap(i)+0x38,start//240),(ap(j)+0x34,end%240),(ap(j)+0x38,end//240),(cam+8,x*32-224),(cam+12,y*32-96),(event,231),(event+4,76),(event+0x14,2),
 (tp(25)+0x50654,0),(WORLD+0xac,ac),(ac+0x808,a),(ac+0x34,x),(ac+0x38,y),(a+0x10,ac),(a+8,0)]:w(u,addr,v)
 if march:
  for addr,v in [(s+1304,1),(s+968,25),(s+972,151),(s+816,1),(event,233),(event+4,83)]:w(u,addr,v)
 u.data['answers']=[0];u.data['default_answer']=-1
 assert invoke(u,'we_party_pick',ui,event) and not u.data['answers'],(i,j,x,y,u.data['selections'][-2:])
 assert u.data['battles'][-1][0]==a and r(u,s+392) and r(u,s+(976 if march else 468))
 print("PASS route interception at real map midpoint",i,j,x,y)
 if not march:
  assert u.data['art_scenes'][-1]==92
  w(u,G+81*4,3)
  invoke(u,'we_test_progress')
  assert not r(u,s+392) and not r(u,s+468) and r(u,s+428)==0xffffffff and r(u,s+1316)==1
  assert not invoke(u,'we_party_pick',ui,event)
  cmd(u,2,0,0,1)
  assert not r(u,s+1316) and r(u,s+428)==237
  assert u.data['art_scenes'][-1]==108
  w(u,CASH[0],100000);w(u,PARENT+0xa0,0)
  u.data['answers']=[1,0,0]
  assert invoke(u,'we_inn_roster',PARENT)
  assert not u.data['answers'] and r(u,s+460)==255 and not r(u,s+428) and not r(u,CASH[0])
  assert r(u,r(u,r(u,MASTERS+4)+8))==269
  print("PASS same campaign: click on road, battle victory, imprisonment, release and tavern contract")

# Camp sortie, with a valid army in town then a civilian in the same slot.
for typ in [3,0]:
 u=ready();s=state(u);rows(u);a=army(1);station(u,a,25)
 for addr,v in [(ui,0x461954),(ui+12,640),(ui+16,480),(ui+0x38,cam),(s+460,254),
                (ap(25)+0x34,8),(ap(25)+0x38,5),(ap(26)+0x34,16),(ap(26)+0x38,5),
                (event,238),(event+4,216),(event+0x14,2),(HOURS,120*24),(a+0x18,typ)]:
  w(u,addr,v)
 u.data['answers']=[0];u.data['default_answer']=-1
 assert invoke(u,'we_party_pick',ui,event)
 assert bool(r(u,s+468))==(typ==0)
 if typ==0:assert u.data['battles'][-1][0]==a
print("PASS camp sortie from nearby garrison, civilian excluded")
