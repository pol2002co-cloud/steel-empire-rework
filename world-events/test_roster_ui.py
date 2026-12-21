"""Test appointment selection, native portrait rendering and real hit areas."""
from test_expedition_native import *
import test_command_ui as ui
from test_officer_legacy import loader, ROWS, blob
from pathlib import Path

u=ready(heroes=5,generics=0)
ctrl=0x13c4000
w(u,ctrl+0x2c,MASTERS)
w(u,ctrl+0x4c,0)
s=state(u)
slot=s+next(n for p,n in u.exp_allocs if p==s)-4

def pick(post,answers):
    u.data.update(answers=list(answers),default_answer=-1)
    chosen=invoke(u,'we_roster_post',PARENT,ctrl,post)
    assert not r(u,slot)
    return chosen

assert pick(1,[3,1])==u.exp_heroes[4] and r(u,ctrl+0x4c)==4
assert pick(18,[-1])==0 and r(u,ctrl+0x4c)==4
assert pick(19,[])==u.exp_heroes[4]
assert pick(18,[3,1])==u.exp_heroes[1]
w(u,u.exp_heroes[0]+4,2)
assert pick(2,[0])==u.exp_heroes[1]
assert not pick(25,[0])
ui.fixture(u)
view=0x13c5000
u.mem_map(blob,0x400000)
u.mem_write(blob,bytes(loader.mem_read(blob,0x400000)))
for k,a in enumerate(u.exp_heroes[:3]):
    u.mem_write(a,bytes(loader.mem_read(ROWS+(255+k)*0x4e4,0x4e4)))
    w(u,a+8,3)
    w(u,view+32+4*k,a)
    assert r(u,a+0xa8)
w(u,slot,view)
title="제1군단장 / 후보 5명  1/2"
u.mem_write(ui.TITLE,title.encode("cp949")+b'\0')
for i,val in enumerate([view+32,5,3,ui.TITLE,s,0,0]):w(u,view+4*i,val)
labels=["기량 %d / 회피 %d / 사기 %d"%(r(u,a+0x70),r(u,a+0x64),r(u,a+0x68)) for a in u.exp_heroes[:3]]+["다음 후보","이전 후보"]
ui.menu(u,20,title,labels)
assert r(u,ui.SEL+0x40)==20 and r(u,ui.SEL+0x44)==view
y=(480-(61+79*3+32*2))//2+34
for i in range(5):
    btn=ui.button(i)
    rect=values(u,btn+4,4)
    expected=[38,y,564,77 if i<3 else 30]
    assert rect==expected,(rect,expected)
    for dx,dy in [(0,0),(22,15),(563,rect[3]-1)]:
        w(u,ui.POINT,38+dx)
        w(u,ui.POINT+4,y+dy)
        assert ui.call(u,0x413b70,ui.POINT,this=ui.SEL)==btn
    assert r(u,btn+0x38)==49+i
    y+=rect[3]+2
w(u,ui.button(1)+0x40,1)
background=ui.backdrop(80)
u.mem_write(ui.BITS,background)
ui.call(u,int(ui.EXPORTS["we_command_draw"],16),ui.SEL)
data=bytes(u.mem_read(ui.BITS,len(background)))
for y in range(480):
    for a,b in ([(0,28),(612,ui.PITCH)] if 59<=y<421 else [(0,ui.PITCH)]):
        assert data[y*ui.PITCH+a:y*ui.PITCH+b]==background[y*ui.PITCH+a:y*ui.PITCH+b]
image=ui.Image.frombytes("P",(ui.PITCH,480),data).crop((0,0,640,480))
image.putpalette((ui.ROOT/"extracted/Data.pak/steel.pal").read_bytes()[:768])
assert len(image.crop((63,95,131,167)).getcolors())>15
image.save(Path("../checks/roster037.png"))
print("PASS: native officer selection, paging, cancellation, occupied candidates, portraits and hit testing")
