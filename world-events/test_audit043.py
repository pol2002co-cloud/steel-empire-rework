"""v0.43 audit fixes driven through the built game: damaged saves, reopened quests, full treasury, boss state."""
import test_expedition_save as S
import test_world_event_simple as Q
from test_expedition_native import CASH, HOURS, PARENT, invoke, r, state, w

# A cut-off or footer-less save is damaged; a real old save has no trace of our state.
u=S.ready_save();s=state(u);w(u,s+8,1234)
assert S.save(u,0)
raw=bytes(u.files['data']['Steel0.Sav'])
base=len(raw)-32-int.from_bytes(raw[-20:-16],'little')
def warned(data):
    u.files['data']['Steel0.Sav']=bytearray(data)
    w(u,state(u)+S.SAVE_BYTES+4,0);S.load(u,0)
    return r(u,state(u)+S.SAVE_BYTES+4)==1  # EXRuntime.warning
assert not warned(raw)
assert warned(raw[:-100]) and warned(raw[:-32]+bytes(32))
assert not warned(raw[:base])
print('PASS cut-off saves warn, intact and pre-expansion saves stay quiet')

# Goods delivered to the goal, then spent before payment: the quest reopens and can still be finished once.
paid=0
for ident,event in enumerate(Q.SIMPLE):
    actions=event['stages'][0]['choices'][0]['actions']
    gold=actions.get('cost_gold',0)
    if not gold or event['goal']['type'] not in ('supply','visit'):continue
    u=Q.fresh();Q.simple_card(u,ident);invoke(u,'we_test_accept',PARENT,0,0);Q.fulfill(u,event)
    if Q.status(u)!=3:continue
    cash=r(u,CASH[0]);w(u,CASH[0],gold-1)
    assert invoke(u,'we_test_claim',PARENT,0)==0 and Q.status(u)==2,event['key']
    assert '진행 중으로' in u.data['texts'][-1][1] and r(u,CASH[0])==gold-1
    w(u,CASH[0],cash);invoke(u,'we_test_progress');assert Q.status(u)==3
    before=Q.money(u);assert invoke(u,'we_test_claim',PARENT,0)==1
    assert Q.money(u)==Q.expected_money(before,actions);paid+=1
assert paid
print('PASS',paid,'quests reopen when their payment is gone, then pay exactly once')

# Moving the show to another legion keeps the shared rest, so the pay cannot be repeated the same day.
u=Q.fresh();Q.army(4);C=Q.G+82*4
w(u,C,(1<<29)|(1<<30)|(3<<13)|(1<<2)|(3<<9))
cash=r(u,CASH[0]);Q.route(u,[2,1,0,0])
config=r(u,C)
assert (config>>9)&15==4 and (config>>13)&65535==3 and config&(1<<29) and not config&(1<<30),hex(config)
assert r(u,CASH[0])==cash
print('PASS a new touring legion waits out the shared rest')

# A machine-only quest whose carrier left after a failed handover goes back to in progress.
reopened=0
for ident,event in enumerate(Q.SIMPLE):
    actions=event['stages'][0]['choices'][0]['actions']
    if event['goal']['type']!='equipment' or any(actions.get('cost_'+k) for k in ('gold','iron','oil','item_id')):continue
    u=Q.fresh();Q.simple_card(u,ident);Q.no_armies(u);invoke(u,'we_test_accept',PARENT,0,0);Q.fulfill(u,event)
    assert Q.status(u)==3,event['key']
    w(u,Q.CARD,r(u,Q.CARD)|1<<24);w(u,Q.army(4)+0x3c,0);w(u,Q.army(4)+0x20,0)
    before=Q.money(u)
    assert invoke(u,'we_test_claim',PARENT,0)==0 and invoke(u,'we_test_claim',PARENT,0)==0
    assert Q.status(u)==2 and Q.money(u)==before,event['key'];reopened+=1
assert reopened
print('PASS',reopened,'machine quests reopen when the carrier is gone')

# Esc leaves an EXIT-border screen and a finished speech page, once per press.
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_ESP
u=Q.fresh();kb=r(u,0x487f3c) or 0x487000
w(u,0x487f3c,kb)
def step(start,stops,esi,setup=()):
    sp=u.reg_read(UC_X86_REG_ESP);u.reg_write(UC_X86_REG_ESP,sp-0x100)
    for off,value in setup:w(u,sp-0x100+off,value)
    u.reg_write(UC_X86_REG_ESI,esi)
    hit=[]
    from unicorn import UC_HOOK_CODE
    h=u.hook_add(UC_HOOK_CODE,lambda m,a,n,d:(hit.append(a),m.emu_stop()) if a in stops else None)
    u.emu_start(start,0,count=400);u.hook_del(h);u.reg_write(UC_X86_REG_ESP,sp)
    assert hit,hex(start)
    return hit[0]
def keys(edge=(),held=()):
    for vk in (13,27,32):w(u,kb+4+vk*4,int(vk in held));w(u,kb+0x404+vk*4,int(vk in edge))
CLOSE,STAY=0x426855,0x426860
frame=lambda border,button:step(0x426848,(CLOSE,STAY),12 if border else 1,((0,0),(0x2c,button)))
keys();assert frame(0,0)==STAY and frame(1,0)==STAY and frame(0,2)==STAY and frame(1,2)==CLOSE
keys(edge=[27]);assert frame(0,0)==CLOSE and frame(0,0)==STAY
NEXT,WAIT=0x412c96,0x412dfd
speech=lambda:step(0x412c81,(NEXT,WAIT),0)
keys();assert speech()==WAIT
keys(held=[32]);assert speech()==NEXT
keys(edge=[27],held=[27]);assert speech()==NEXT and speech()==WAIT
print('PASS Esc closes one screen or one speech page per press')
