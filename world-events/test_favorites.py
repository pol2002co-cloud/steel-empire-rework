"""Verify the clickable stars in the actual roster, then its real filtered menu and save path."""
from test_roster_ui import u,ui,s,view
from test_expedition_native import r,w,invoke,state,ready,CASH,HOURS,MASTERS,PARENT,tp
from test_officer_legacy import CM, ROWS, loader
from test_expedition_save import ready_save,save,load
from pathlib import Path

FAVORITES=7032
def set_star(u,s,ident):
    ptr=s+FAVORITES+4*(ident//32)
    w(u,ptr,r(u,ptr)|(1<<(ident%32)))

def press(i,key,flags=0,x=490,y=56):
    button=ui.button(i)
    if key:
        w(u,ui.KEYBOARD+0x404+key*4,1)
        ui.call(u,r(u,r(u,ui.SEL)+8),this=ui.SEL)
    else:
        w(u,ui.POINT,x)
        w(u,ui.POINT+4,y)
        w(u,ui.POINT+0x14,flags)
        ui.call(u,r(u,r(u,button)+12),ui.POINT,this=button)

def open_view():
    w(u,ui.SEL+0x28,1)
    w(u,ui.SEL+0x2c,0xffffffff)
    w(u,view+24,0)

ptr=s+FAVORITES+32
open_view()
press(1,0,2)
assert not r(u,ptr) and r(u,0x4880e0)==ui.button(1)
press(1,0,4)
assert r(u,ptr)==2 and not r(u,0x4880e0)
assert not r(u,ui.SEL+0x28) and r(u,ui.SEL+0x2c)==0xffffffff and r(u,view+24)==1
ui.call(u,int(ui.EXPORTS["we_command_draw"],16),ui.SEL)
data=bytes(u.mem_read(ui.BITS,ui.PITCH*480))
img=ui.Image.frombytes("P",(ui.PITCH,480),data).crop((0,0,640,480))
img.putpalette((ui.ROOT/"extracted/Data.pak/steel.pal").read_bytes()[:768])
img.save(Path("../checks/favorites037.png"))
open_view()
press(1,0,2,x=217)
press(1,0,4)
assert r(u,ptr)==2 and r(u,ui.SEL+0x28) and not r(u,view+24)
press(1,0,2)
press(1,0,4,x=217)
assert r(u,ptr)==2 and r(u,ui.SEL+0x28) and not r(u,view+24)
press(1,ord('7'))
assert not r(u,ptr) and r(u,view+24)==1
open_view()
press(0,0,2,x=217)
press(0,0,4,x=217)
assert not r(u,ptr) and r(u,ui.SEL+0x2c)==0 and not r(u,view+24)
open_view()
press(0,ord('3'))
assert r(u,ui.SEL+0x2c)==2
for ident,kind in ((2,1),(278,1),(278,3),(14,3),(30,1),(400,3)):
    open_view()
    w(u,u.exp_heroes[0],ident)
    w(u,u.exp_heroes[0]+8,kind)
    press(0,ord('6'))
    assert not r(u,view+24) and bytes(u.mem_read(s+FAVORITES,40))==bytes(40)
print("PASS star press/release, cancel drag, hotkeys, ordinary click, shared soldier exclusions")

m=ready_save(heroes=9,generics=0)
stateptr=state(m)
people=m.exp_heroes
ctrl=0x13c4000
w(m,ctrl+0x2c,MASTERS)
w(m,ctrl+0x4c,0)
def pick(*answers):
    m.data.update(answers=list(answers),default_answer=-1)
    return invoke(m,"we_roster_post",PARENT,ctrl,1)

for a in people:
    m.mem_write(a+0x18,b"same name\0")
for i in [8,4,6,3]:
    set_star(m,stateptr,r(m,people[i]))
assert pick(0)==people[3]
assert pick(1)==people[4]
assert pick(2)==people[6]
assert pick(3,0)==people[8] and r(m,ctrl+0x4c)==8
assert pick(3,1)==people[0]
assert pick(4,2)==people[7]
assert not pick(-1) and r(m,ctrl+0x4c)==7
assert save(m,0)
m.mem_write(stateptr+FAVORITES,bytes(40))
assert save(m,1)
load(m,0)
assert pick(0)==people[3] and pick(3,0)==people[8]
load(m,1)
assert not any(m.mem_read(state(m)+FAVORITES,40))
for field,val,word in [(4,2,'파견'),(0x10,10,'파견'),(0x10,2,'출격'),(0x14,4,'보직')]:
    w(m,people[2]+field,val)
    set_star(m,state(m),r(m,people[2]))
    assert not pick(0,-1)
    assert word in m.data["selections"][-1][0],m.data["selections"][-1]
    assert pick(0,1)==people[0]
    w(m,people[2]+field,0)
print("PASS stable global sort, identical names, previous/next, unavailable officers, save/reload isolation")

v=ready(heroes=0,generics=0)
v.mem_map(CM,0x60000)
v.mem_write(CM,bytes(loader.mem_read(CM,0x60000)))
w(v,0x4880e8,CM)
w(v,PARENT+0x50,tp(1))
w(v,HOURS,60*24)
w(v,CASH[0],1000000)
set_star(v,state(v),268)
def hire():
    v.data.update(answers=[3,2,0,0,-1],default_answer=-1)
    invoke(v,'we_city_services',PARENT)
hire()
assert r(v,r(v,MASTERS+4)+8) and r(v,r(v,r(v,MASTERS+4)+8))==268
assert r(v,CASH[0])==920000
v.data.update(answers=[3,2,0,-1],default_answer=-1)
invoke(v,'we_city_services',PARENT)
assert "계약 완료" in v.data['selections'][-1][0]
assert r(v,CASH[0])==920000 and r(v,tp(1)+0x50a50)==1
print("PASS contract mapping after sort, already hired and no double charge")

v=ready(heroes=5,generics=0)
w(v,PARENT+0x50,tp(1))
for a in v.exp_heroes:w(v,a+0x80,0x40000000)
set_star(v,state(v),r(v,v.exp_heroes[4]))
v.data.update(answers=[3,0,1,0,0],default_answer=-1)
invoke(v,'we_city_services',PARENT)
assert r(v,v.exp_heroes[4]+0x80)&0x400000
assert all(r(v,a+0x80)==0x40000000 for a in v.exp_heroes[:4])
print('PASS prestige favorite on second page equipped personally')
