"""Physical commodity trading via the compiled F7 menu. Prices in gelder."""
from test_expedition_native import *
import re,struct

u=ready()
s=state(u)
a=army(1)
no_armies(u)
station(u,a,1)
w(u,PARENT+0x50,tp(1))
w(u,r(u,a+0x34),14)
w(u,tp(1)+0x10,3)  # Home remains accessible with the capital flags set.
w(u,tp(8)+0x10,0)
def visit_city(city):
    w(u,PARENT+0x50,tp(city))
def cash():
    return r(u,CASH[0])
def hold(g=0,army_no=1):
    return struct.unpack('<HBB',u.mem_read(s+3460+100*(army_no-1)+4*g,4))
def trade(*choices):
    f=2 if r(u,PARENT+0x50)==tp(1) else 0
    u.data.update(answers=[f,*choices],default_answer=-1,selections=[],texts=[])
    assert invoke(u,'we_city_services',PARENT)
    assert not u.data['answers'],(choices,u.data['selections'],u.data['texts'])
    assert not r(u,G+82*4)&0x80000000
    return u.data['selections'][2:]
def prices():
    result=trade(2,0,-1)
    return tuple(map(int,re.findall(r'\d+',result[0][0])))
def assert_cargo(q,basis,city=1):
    assert hold()==(basis//100,q,city if q else 0),hold()
    assert r(u,s+3456)==(14 if q else 0)

start=cash()
result=trade(2,0,-1)
assert '[산지]' in result[0][0]
offers=[list(map(int,re.findall(r'\d+',line))) for line in result[1][:3]]
ask,bid=prices()
assert ask>bid and offers[0][1]>=offers[1][1]>=offers[2][1]>ask
assert all(price-ask==margin and city!=1 for city,price,margin in offers)
trade(0,0,1,1) # cancel purchase
assert cash()==start
assert_cargo(0,0)
trade(0,0,1,0,-1)
assert cash()==start-ask*5
assert_cargo(5,5*ask)
assert prices()[1]<ask
ask2=prices()[0]
trade(0,0,0,0,-1)
cost=5*ask+ask2
assert_cargo(6,cost)
assert cash()==start-cost
visit_city(8)
trade(1)
assert cash()==start-cost
assert_cargo(6,cost)
station(u,a,8)
offer=prices()[1]
assert offer>ask2
trade(1,0,1,1)
assert_cargo(6,cost)
w(u,CASH[0],1999999900)
trade(1,0,1,0)
assert_cargo(6,cost)
assert cash()==1999999900
w(u,CASH[0],start-cost)
trade(1,0,1,0)
assert_cargo(1,cost-(cost//100*5//6)*100)
assert cash()==start-cost+offer*5
offer2=prices()[1]
trade(1,0,0,0)
assert_cargo(0,0)
assert cash()==start-cost+offer*5+offer2
assert any('실현 손익' in msg for _,msg in u.data['texts'])
before=cash()
trade(1)
assert cash()==before
print('PASS home flags, top three, firm quote, cancel, mixed basis, absent carrier, cap, partial sale, no double payment')

station(u,a,1)
visit_city(1)
w(u,CASH[0],0)
trade(0,0)
assert_cargo(0,0)
w(u,CASH[0],start)
trade(0,0,2,0,-1)
assert hold()[1]==18
trade(0,1)
assert hold(1)[1]==0
w(u,r(u,a+0x34),15)
trade(1,1)
assert hold()[1]==18
trade(1,0)
assert_cargo(0,0)
w(u,r(u,a+0x34),14)
w(u,a+0x18,3)
prior=prices()
w(u,s+20,3<<14)
assert prices()[0]<prior[0] and prices()[1]==prior[1]
trade(0,0,1,0,-1)
trade(0,3,3,1,2,0,-1)
assert hold()[1]==5 and hold(7)[1]==43
ask,bid=prices()
shift(u,7)
assert prices()!=(ask,bid)
assert hold()[1]==5 and hold(7)[1]==43
print('PASS affordability, military and civilian holds, chief replacement, eight commodities, weekly rates, research')
# Every market price after the largest quantity swing stays below the ask.
for city in (1,2,3,4,5,7,8,9,10,11):
    visit_city(city)
    w(u,tp(city)+0x10,0)
    for good in range(8):
        w(u,s+4620,r(u,HOURS)//24//7)
        loc=s+4356+(r(u,tp(city)+8)-1)*24+good
        u.mem_write(loc,b'\xfb')
        def current():
            items=trade(2,*([3]*(good//3)),-1)
            line=items[-1][good%3]
            return list(map(int,re.findall(r'\d+',line)))
        ask=current()[0]
        u.mem_write(loc,b'\x05')
        assert current()[1]<ask
print('PASS no instant same-city profit after research and maximum demand shock')

# Only a purchase or the cargo ledger may issue a movement order.
u=ready()
s=state(u)
no_armies(u)
station(u,a,1)
visit_city(1)
w(u,r(u,a+0x34),14)
trade(0,0,1,0,0,1)
assert r(u,a+8)==tp(1) and hold()[1]==5
dest=int(re.search(r'도시(\d+)',u.data['selections'][-2][0])[1])
sea=25<=dest<=30
hot=(dest+r(u,HOURS)//240)%4==1
foe='해적' if sea else '용병단' if hot else '산적'
distance=sum(abs(r(u,ap(dest)+k)-r(u,ap(1)+k)) for k in (0x34,0x38))
risk=(52 if sea else 16 if distance<=18 else 30)+16*hot
assert any(f'{foe} 조우 위험 {risk}%' in text for _,text in u.data['texts'])
trade(3,0,0,0,0)
assert not r(u,a+8) and r(u,a+0x10) and hold()[1]==5
assert any('이동 명령을 내렸습니다' in text for _,text in u.data['texts'])
print('PASS route cancellation, reopen ledger and dispatch selected carrier')

