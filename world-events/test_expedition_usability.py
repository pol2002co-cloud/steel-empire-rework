"""Real F8 expedition flow, repeat convenience, preview and rare passives."""
from test_expedition_native import *
checks=0

def route(u,answers):
 u.data['answers']=answers;return invoke(u,'we_router',PARENT)

# Recommended captain is mission-aware and chosen before costs/people change.
u=ready();w(u,HEROES+2*0x500+0x48,80);w(u,HEROES+2*0x500+0x70,150)
assert route(u,[3,0,0,0,0,3])==1
a=invoke(u,'ex_resolve',tp(1),0)
assert a and r(u,a+0x34)==HEROES+2*0x500,'Recommended captain was not ranked first'
assert any('자동 추천' in text for title,text in u.data['texts'])
assert any('엑제로스 공국행' in text and '대장 Hero32' in text and '영웅 1명' in text
           for title,text in u.data['texts'])
assert any('제1파견대 출발' in text and '대장 Hero32' in text for title,text in u.data['texts'])
assert u.data['art_scenes'].count(14)>=2
assert any('순수익' in text and '차질' in text for title,text in u.data['texts']);checks+=1

# Repeat an active mission with fresh people; its original party is untouched.
u=ready();assert start(u,3);a=invoke(u,'ex_resolve',tp(1),0)
before=bytes(u.mem_read(a,0x55b0));cash=r(u,CASH[0])
assert route(u,[3,1,0,0,0,3])==1
assert r(u,run(u,1))==1 and r(u,run(u,1)+4)==3
assert bytes(u.mem_read(a,0x55b0))==before
assert r(u,CASH[0])==cash-MISSIONS[3]['cost'];checks+=1

# Cancelling a repeated dispatch never reserves or charges a second party.
u=ready();assert start(u);cash=r(u,CASH[0]);people=bytes(u.mem_read(PEOPLE,0x18000))
route(u,[3,1,0,0,1,3])
assert not r(u,run(u,1)) and r(u,CASH[0])==cash
assert bytes(u.mem_read(PEOPLE,0x18000))==people;checks+=1

for delay,label in ((0,'진행'),(30,'지연'),(37,'정산')):
 u=ready();assert start(u,roll=99)
 if delay:advance(u,delay)
 route(u,[3,1,-1,3])
 assert any(label in item for options in u.data['selections'] for item in options),label
 checks+=1

# Crystal affects new departures only, including short exploration trips.
for mission,m in enumerate(MISSIONS):
 u=ready();discover(u);w(u,state(u)+16,8)
 assert start(u,mission)
 assert r(u,run(u)+16)-r(u,run(u)+12)==max(1,(m['days']*4+4)//5)
 checks+=1
u=ready();assert start(u);due=r(u,run(u)+16);w(u,state(u)+16,8)
invoke(u,'we_tick',PARENT);assert r(u,run(u)+16)==due;checks+=1

# Star compass is additive/capped; sage XP is native and paid only once.
u=ready();assert start(u);chance=r(u,run(u)+20)
u=ready();w(u,state(u)+16,4);assert start(u)
assert r(u,run(u)+20)==min(95,chance+5);checks+=1
u=ready(heroes=3,generics=0);w(u,state(u)+16,16);assert start(u)
advance(u,30);assert pump_ex(u) and not r(u,run(u))
assert sum(xp for p,xp in u.exp_awards)==3*500
paid=list(u.exp_awards);assert not pump_ex(u) and u.exp_awards==paid;checks+=1

report=dict(status='passed',cases=checks,engine_sha256=hashlib.sha256(binary).hexdigest(),
 coverage=['F8 recommendation, net/penalty preview and repeated mission fresh-party/cancel',
 'Readable travel/delay/settlement statuses','Three rare passives, short trips, no retroactive deadline or duplicate XP'],
 scoped_mocks=['Native expedition fixture UI drawing/selection and Windows property APIs'],not_checked=['Hardware visual playtest'])
(ROOT/'test-expedition-usability-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS expedition usability:',checks,'compiled UI/passive cases')

# Research is a separate Forum service. Buying local goods does not require a license.
def services(u,*answers):
 u.data['answers']=list(answers)
 u.data['selections'].clear()
 assert invoke(u,'we_city_services',PARENT)==1
 assert not u.data['answers'] and not r(u,G+82*4)&0x80000000
 return u.data['selections']

u=ready();s=state(u)
w(u,PARENT+0x50,tp(1))
station(u,army(1),1)
before=money(u)
assert route(u,[3,2,4,0,0,0,1,3])==1 and not u.data['answers']
assert money(u)==before and '18개' in u.data['selections'][-3][2]
services(u,0,0,4,1)
assert not (r(u,s+16)>>18)&7 and money(u)==before
for index,days in enumerate((8,16)):
 services(u,0,0,4,index,0)
 assert (r(u,s+16)>>18)&7==6+index
 advance(u,days)
 assert r(u,s+20)&(1<<(14+index))
before=money(u)
assert route(u,[3,2,4,0,0,0,0,4,3])==1 and not u.data['answers']
paid=money(u)
assert '30개' in u.data['selections'][-4][2] and f'{before[0]-paid[0]:,}겔더' in u.data['selections'][-3][0]
assert paid[0]<before[0] and paid[1:]==before[1:]
assert not ((r(u,s+16)>>5)&511)
w(u,PARENT+0x50,tp(40))
station(u,army(2),40)
services(u,0,1)
assert money(u)==paid
station(u,army(1),40)
sale=services(u,0,1,0,0,0)
after=money(u)
assert after[0]>before[0] and f'{after[0]-paid[0]:,}겔더' in sale[-1][0]
services(u,0,1)
assert money(u)==after
print("PASS trade research, F8 regional purchase, wrong carrier, one sale at the local price")

# Legacy contracts used bits 5..13 in artifacts, and bit 13 plus the top
# half of completed. Keep relics, research, and mission progress intact.
for good,cost in enumerate((30000,45000,25000,20000,48000,55000,32000,64000)):
 u=ready();s=state(u);a=army(1)
 station(u,a,40)
 w(u,PARENT+0x50,tp(1))
 base=(0x1401f,0xc007)
 w(u,s+16,base[0]|(40<<5)|((good&3)<<12))
 w(u,s+20,base[1]|((good>>2)<<13)|(1<<16)|(r(u,r(u,a+0x34))<<20))
 saved=values(u,s+16,2)
 before=money(u)
 refund=services(u,2,3,0,1)
 assert '원금 환급' in refund[-1][0] and f'{cost:,}겔더' in refund[-1][0]
 assert money(u)==before and values(u,s+16,2)==saved
 deliver=good%2
 entry=0 if deliver else 2
 if deliver:
  w(u,PARENT+0x50,tp(40))
  # A different commander is only offered a refund.
  chief=r(u,a+0x34);ident=r(u,chief);w(u,chief,ident+1)
  assert '원금 환급' in services(u,entry,3,0,1)[-1][0]
  w(u,chief,ident)
 w(u,CASH[0],2000000000)
 services(u,entry,3,0,0)
 assert r(u,CASH[0])==2000000000 and values(u,s+16,2)==saved
 w(u,CASH[0],before[0])
 settled=services(u,entry,3,0,0)
 # Fixture distance from (2,1) to (80,7) is 84. Settlement pays 136%.
 credit=cost*136//100 if deliver else cost
 assert f'{credit:,}겔더' in settled[-1][0]
 assert money(u)==(before[0]+credit,*before[1:]) and tuple(values(u,s+16,2))==base
 assert '이전 계약' not in services(u,entry,3)[1][3]
 assert money(u)==(before[0]+credit,*before[1:])
print("PASS all eight old quotes, refund, settlement, wrong captain, cash cap and no duplicate payment")
u=ready()
w(u,PARENT+0x50,tp(1))
s=state(u)
for index,days in enumerate((10,15,20,15,12)):
 option=0 if index<3 else index-2
 services(u,0,0,option,0)
 assert (r(u,s+16)>>18)&7==index+1
 assert u.data['art_menus'][-3:]==[123,16,18 if index<3 else index+16],(index,u.data['art_menus'])
 advance(u,days-1)
 assert (r(u,s+16)>>18)&7==index+1
 assert u.data['art_menus'][-3:]==[123,16,18 if index<3 else index+16],(index,u.data['art_menus'])
 advance(u,1)
 assert not (r(u,s+16)>>18)&7
 if index<3:assert invoke(u,'we_research_wages',100000)==95000-index*5000
a=army(1)
actor,deputy,vehicle=0x1385000,0x1386000,0x1387000
w(u,actor+8,a);w(u,actor+0x28,5)
assert invoke(u,'we_research_marine',actor,40)==55
w(u,actor+0x28,4)
assert invoke(u,'we_research_marine',actor,40)==40
w(u,WORLD+0xac,actor);w(u,actor+0x808,a);w(u,a+0x10,actor);w(u,a+8,0);w(u,a+0x18,1)
w(u,a+0x38,deputy);w(u,deputy+0x38,11);w(u,deputy+0x54,100)
w(u,a+0x3c,vehicle);w(u,vehicle+0x54,80);w(u,vehicle+0x58,100)
advance(u,1)
assert r(u,vehicle+0x54)==85
invoke(u,'we_tick',PARENT)
assert r(u,vehicle+0x54)==85
w(u,deputy+0x54,0);advance(u,1)
assert r(u,vehicle+0x54)==85
print("PASS research queue, wages, marine defense and daily repairs")

u=ready()
w(u,PARENT+0x50,tp(1))
u.data['answers']=[0,0,0,0]
assert invoke(u,'we_city_services',PARENT)==1
assert (r(u,state(u)+16)>>18)&7==1
u.data['answers']=[1,3]
assert invoke(u,'we_city_services',PARENT)==1
w(u,PARENT+0x50,tp(2))
u.data['answers']=[2]
assert invoke(u,'we_city_services',PARENT)==1
w(u,0x4880e0,1)
assert invoke(u,'we_city_services',PARENT)==0
print("PASS separate city services entry, research, expedition, remote commerce and modal guard")

for kind,answers,expected in ((17,[1,0,0,0],1),(6,[1,2],1),(20,[1,3],1),(1,[1,3,3],1),(17,[0],0),(19,[0],0)):
 u=ready();home=tp(1);building=home+0x53000
 w(u,PARENT+0x50,home);w(u,building+4,home);w(u,building+8,1);w(u,building+0xc,kind)
 u.data['answers']=answers
 if expected:
  # Call the native building dispatch entry with its original thiscall ABI.
  top=0x13e0000;w(u,top,STOP);w(u,top+4,building)
  u.reg_write(UC_X86_REG_ESP,top);u.reg_write(UC_X86_REG_ECX,PARENT)
  u.emu_start(0x42f220,STOP,count=3000000)
  assert u.reg_read(UC_X86_REG_EIP)==STOP and u.reg_read(UC_X86_REG_ESP)==top+8
  if kind==17:assert ((r(u,state(u)+16)>>18)&7)==1
 else:
  assert invoke(u,'we_building_services',PARENT,building)==0
print("PASS native building launch, stock dialog fallthrough and four service routes")

u=ready();ss=state(u)
allocation={63:(13,14,16),65:(3,4,5),66:(6,7,9,11),67:(8,10,12,15),69:(1,2,23),71:(22,24)}
for city,models in allocation.items():
 for model in models:assert bool(invoke(u,'we_market_allowed',tp(city),model))==(model in (4,6))
w(u,ss+12,7);w(u,ss+20,16)
for city,models in allocation.items():
 for model in (*range(1,17),22,23,24):
  assert bool(invoke(u,'we_market_allowed',tp(city),model))==(model in models or model==(6 if city in (63,66,67) else 4))
assert not invoke(u,'we_market_allowed',tp(1),13)
head,shop,keep,drop=(0x13a3000+i*0x100 for i in range(4))
for address,value in ((shop+0x5c,head),(shop+0x60,2),(head,keep),(head+4,drop),(keep,drop),(keep+4,head),(keep+12,13),(drop,head),(drop+4,keep),(drop+12,7)):
 w(u,address,value)
invoke(u,'we_market_prune',tp(63),shop)
assert r(u,shop+0x60)==1 and r(u,keep)==head and r(u,head+4)==keep
w(u,PARENT+0x50,tp(69));before=r(u,CASH[0]);prior=len(u.data['grants'])
u.data['answers']=[3,0,0]
assert invoke(u,'we_city_services',PARENT)
assert r(u,CASH[0])==before-320000 and u.data['grants'][prior]==('give_machine',(tp(1),1))
print("PASS locked and unlocked stock, six capitals, list pruning and purchase")
