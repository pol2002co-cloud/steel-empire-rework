"""Real strategic tick, same-army handoff via map and both defense commands."""
from test_command import *
import test_world_event_actions as WA
from terrain import routes
donor=WA.fixture()
start,end,seq=list(routes())[8+23][2:]
for mode in ('map','town','militia','retreat'):
 u=ready();s=state(u);rows(u)
 if not any(lo==0 for lo,hi,p in u.mem_regions()):u.mem_map(0,4096)
 u.mem_map(0x1600000,0x30000)
 mm=0x1600000;im=mm+0x10000
 u.mem_write(mm+256,bytes(donor.mem_read(WA.MRECS,24*0x1a8)))
 u.mem_write(im+256,bytes(donor.mem_read(WA.IRECS,82*0x10c)))
 head=WORLD+0x500;pan=0x13b0000;cam=pan+0x400;ev=cam+0x400;other=0x1381000;a=army(1)
 for p,v in [(mm,24),(mm+4,mm+256),(im,82),(im+4,im+256),(0x4880ec,im),(0x4880f0,mm),(0x48cc1c,0x13b8000),
    (WORLD+0x3d4,head),(head,head),(head+4,head),(tp(25)+8,3),(tp(25)+0x10,0),
    (ap(63)+0x34,start%240),(ap(63)+0x38,start//240),(ap(25)+0x34,end%240),(ap(25)+0x38,end//240),
    (s+1304,1),(s+968,25),(s+972,151),(s+816,1),(s+1040,1),(HOURS,144*24),(PARENT+0x50,tp(25))]:
    w(u,p,v)
 frames=[]
 def edge(v,pc,size,d):
    sp=v.reg_read(UC_X86_REG_ESP)
    if pc in (0x41d080,0x41d0f0,0x41f4f0,0x413e00,0x41efd0):ret(v)
    elif pc==0x41d160:ret(v,4)
    elif pc==0x413f80:ret(v,8)
    elif pc in (0x442800,0x446310,0x413d80):v.reg_write(UC_X86_REG_EAX,v.reg_read(UC_X86_REG_ECX));ret(v)
    elif pc==0x4438f0:frames.append(r(v,sp+4));ret(v,4)
 for pc in (0x41d080,0x41d0f0,0x41f4f0,0x413e00,0x41efd0,0x41d160,0x413f80,0x442800,0x446310,0x413d80,0x4438f0):
    u.hook_add(UC_HOOK_CODE,edge,begin=pc,end=pc)
 station(u,a,25)
 invoke(u,'we_tick',PARENT)
 act=r(u,r(u,head)+8);assert act and r(u,act+12)==manifest['march']['id']
 foe=r(u,act+0x808)
 w(u,HOURS,147*24);invoke(u,'we_tick',PARENT)
 x,y=seq[len(seq)//2]%240,seq[len(seq)//2]//240
 assert (r(u,act+0x34),r(u,act+0x38))==(x,y)
 u.data['default_answer']=-1
 if mode in ('map','retreat'):
    for p,v in [(pan,0x461954),(pan+12,640),(pan+16,480),(pan+0x38,cam),(s+460,254),
       (cam+8,x*32-224),(cam+12,y*32-96),(ev,240),(ev+4,111),(ev+0x14,2),
       (tp(25)+0x50654,0),(WORLD+0xac+4*96,other),(other+0x808,a),(other+0x34,x+3),(other+0x38,y),(a+0x10,other),(a+8,0)]:
        w(u,p,v)
    assert invoke(u,'we_party_pick',pan,ev) and not frames
    assert any('진군' in t[1] for t in u.data['texts']),u.data['texts'][-3:]
    w(u,other+0x34,x+2);u.data['answers']=[1]
    assert invoke(u,'we_party_pick',pan,ev) and not frames and not u.data['answers']
    u.data['answers']=[0];assert invoke(u,'we_party_pick',pan,ev)
 else:
    cmd(u,3,3,*([0] if mode=='militia' else [1]))
 assert len(frames)==1 and r(u,frames[0]+0x50)==foe,(mode,u.data['selections'][-4:],u.data['texts'][-2:],u.data['battles'])
 assert not r(u,WORLD+0x3d8) and r(u,s+976)==1
 w(u,G+81*4,2 if mode=='retreat' else 3);invoke(u,'we_tick',PARENT)
 assert r(u,s+968)==0 and not r(u,s+976)
 assert r(u,s+1312)==(25 if mode=='retreat' else 0)
 print('PASS',mode,'original march roster on board, no duplicate, correct city result')
