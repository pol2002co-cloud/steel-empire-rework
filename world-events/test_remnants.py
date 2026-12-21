"""Simulate six distinct lost headquarters, a city raid and actual field interception."""
from test_expedition_native import *
HOMES=[63,65,66,67,69,71]
START=4640
def stage(u,s,i=0):return values(u,s+START+12*i,3)
def tick(u,s,day):
    w(u,HOURS,day*24)
    invoke(u,'we_remnant_tick',s)
def scenario(mask=1):
    u=ready();s=state(u)
    for c in range(2,63):w(u,tp(c)+0x10,2)
    w(u,G+94*4,0x43504e31);w(u,G+96*4,mask)
    w(u,tp(25)+8,3);w(u,tp(25)+0x10,0)
    w(u,ap(25)+0x34,20);w(u,ap(25)+0x38,8)
    for i,h in enumerate(HOMES):
        w(u,ap(h)+0x34,8+i);w(u,ap(h)+0x38,8)
        u.mem_write(tp(h)+0x50654,bytes(60))
    u.mem_write(tp(25)+0x50654,bytes(60))
    w(u,CASH[0],1000000);tick(u,s,100)
    return u,s
u,s=scenario(63)
for i in range(6):
    assert stage(u,s,i)==[105+3*i,0,4]
tick(u,s,105)
assert stage(u,s)==[113,25,1] and stage(u,s,1)[2]==4
x=0x13b1000
def position(u,s):
    assert invoke(u,'we_remnant_position',s,0,x,x+4)
    return values(u,x,2)
assert position(u,s)==[256,256]
tick(u,s,109);assert position(u,s)==[448,256]
tick(u,s,113);assert stage(u,s)[2]==2
tick(u,s,116);assert stage(u,s)==[124,25,3] and r(u,CASH[0])==980000
tick(u,s,120);assert position(u,s)==[448,256]
tick(u,s,124);assert not r(u,G+96*4)&1 and u.mem_read(s+4624,1)[0]==1
print('PASS independent camps, road to city, bounded loot, return to HQ, reopen siege at gate')
u,s=scenario()
w(u,s+716+25*4,2)
tick(u,s,105);tick(u,s,113);tick(u,s,116)
assert r(u,CASH[0])==1000000
station(u,army(1),63);tick(u,s,124)
assert r(u,G+96*4)&1 and stage(u,s)[2]==4
w(u,s+1044,1);tick(u,s,174);assert stage(u,s)==[0,0,0]
print('PASS stationed army defense, protected city, truce')
u,s=scenario()
w(u,s+460,255)
tick(u,s,105);tick(u,s,109)
panel=0x13b0000;cam=panel+0x400;event=cam+0x400;ac=0x1381000;a=army(1)
station(u,a,25)
for addr,v in [(panel,0x461954),(panel+12,640),(panel+16,480),(panel+0x38,cam),(cam+8,224),(cam+12,160),(tp(25)+0x50654,0),(WORLD+0xac,ac),(ac+0x808,a),(ac+0x34,12),(ac+0x38,8),(a+0x10,ac),(a+8,0),(event,240),(event+4,112),(event+0x14,2)]:w(u,addr,v)
u.data.update(answers=[0],default_answer=-1)
assert invoke(u,'we_party_pick',panel,event) and not u.data['answers']
assert u.data['battles'][-1]==(a,27*256+88) and r(u,s+4712)==1
w(u,G+81*4,3);invoke(u,'we_tick',PARENT)
assert not r(u,s+4712) and not r(u,s+392) and stage(u,s)[2]==4 and r(u,CASH[0])>=1080000
print('PASS field hit, army interception, victory and one payout')

