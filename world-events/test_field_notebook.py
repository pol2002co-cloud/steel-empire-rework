"""Exercise the actual F8, native camera/command paths, startup and shop data."""
from test_world_events_native import fixture, invoke, tp, ap, army, PARENT, WORLD, G, r, w, name, ret, setup, manifest, ROOT, UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_HOOK_CODE
from archive import entries
import struct

def menu(u, answers):
    u.data.update(answers=list(answers), default_answer=-1)
    invoke(u, "we_router", PARENT)
    assert not u.data['answers'], u.data['selections']

u=fixture()
menu(u,[2,0,2,0,0,0,0,2,4])  # friendly city, garrison, four real legions
assert any('제4군단' in text for _,text in u.data['texts'])
assert any('공항 있음' in text for _,text in u.data['texts'])
assert u.data['art_scenes'].count(23)==2  # Four garrisons appear in two groups.
assert 26 in u.data['art_scenes'] and 23 in u.data['art_menus'] and 26 in u.data['art_menus']
assert not u.data['visits']

# Open the map city via a delivery without changing the order or deploying anyone.
mgr,head,node=0x13a4000,0x13a4040,0x13a4080
w(u,0x48d394,mgr);w(u,mgr+4,head);w(u,mgr+8,1);w(u,head,node);w(u,node,head)
w(u,node+8,2);w(u,node+12,1);w(u,node+24,3)
w(u,ap(3)+0x14,1)  # A contested commission target is still visible in the field notebook.
w(u,PARENT,0x461954);w(u,PARENT+0x38,0x13a6000)
camera=[]
def pan(uc,pc,size,_):
    sp=uc.reg_read(UC_X86_REG_ESP)
    assert uc.reg_read(UC_X86_REG_ECX)==PARENT
    camera.append(tuple(r(uc,sp+k) for k in (4,8,12)));ret(uc,12)
u.hook_add(UC_HOOK_CODE,pan,begin=0x41c070,end=0x41c070)
menu(u,[2,0,1,0,4])
assert camera==[(0x1388,(r(u,ap(3)+0x34)-10)&0xffffffff,(r(u,ap(3)+0x38)-5)&0xffffffff)]
assert r(u,node+8)==2 and r(u,army(1)+8)==tp(2)
# Cancelling the order exits the city and returns to the notebook.
menu(u,[2,0,1,0,1,1,1,4])
assert not u.data['visits'] and r(u,army(2)+8)==tp(2)
menu(u,[2,0,1,0,1,1,0])
assert r(u,army(2)+8)==0 and r(u,r(u,army(2)+0x10)+0x50)==ap(3)
assert r(u,node+8)==2

u=fixture()
menu(u,[2,0,1,4])   # empty filter
assert any('조건에 맞는 도시' in text for _,text in u.data['texts'])
menu(u,[2,0,0,0,-1,-1,4])  # back from nested alphabetical ranges
assert all(len(page)<=5 for page in u.data['selections'])

def opening(value):
    u=setup();stack=0x13e0000;controller=0x1100000;stub=0x5ff200
    from test_patch import UC_X86_REG_ESI, UC_X86_REG_EIP
    u.reg_write(UC_X86_REG_ESI,controller);u.reg_write(UC_X86_REG_ESP,stack)
    w(u,0x460140,stub)
    def getenv(uc,pc,size,_):
        sp=uc.reg_read(UC_X86_REG_ESP)
        assert name(uc,r(uc,sp+4))=='STEEL_REWORK_QUICK_START'
        if value:uc.mem_write(r(uc,sp+8),value+b'\0')
        uc.reg_write(UC_X86_REG_EAX,len(value));ret(uc,12)
    u.hook_add(UC_HOOK_CODE,getenv,begin=stub,end=stub)
    u.emu_start(0x44479a,0x4447a1,count=50)
    assert u.reg_read(UC_X86_REG_EIP)==0x4447a1 and u.reg_read(UC_X86_REG_ESP)==stack
    return r(u,controller+0x34)
assert [opening(v) for v in (b'',b'0',b'1',b'11')]==[0,0,2,0]

def duration(pc,job):
    u=setup();director=0x1100000;building=0x1101000;stop=0x5ff000;sp=0x13e0000
    w(u,director+0x38,job);w(u,director+0x48,60);w(u,building+4,tp(1));w(u,building+0xc,7)
    def appointed(uc,pc,size,_):
        uc.reg_write(UC_X86_REG_EAX,director);ret(uc,4)
    u.hook_add(UC_HOOK_CODE,appointed,begin=0x437190,end=0x437190)
    w(u,sp,stop);w(u,sp+4,30);w(u,sp+8,600)
    u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(UC_X86_REG_ECX,building)
    u.emu_start(pc,stop,count=150)
    return u.reg_read(UC_X86_REG_EAX)
for pc,job in ((0x4331b0,8),(0x433800,11),(0x434110,11),(0x431750,12)):
    assert 0<duration(pc,job)<duration(pc,1),(hex(pc),duration(pc,job),duration(pc,1))

pak=(ROOT/'package/patch104.pak').read_bytes()
packed={n:pak[o:o+s] for n,f,o,s,_ in entries(pak)}
calibers=(30,35,55,65,75);changed=0
for path in (ROOT/'extracted/patch102.pak').glob('*.cmp'):
    original=path.read_bytes();after=packed.get(path.name,original)
    for caliber in calibers:
        wrong=(f'{caliber}mm 바추카\0').encode('cp949');right=(f'{caliber}mm 바주카\0').encode('cp949')
        if wrong in original:
            changed+=original.count(wrong)
            assert wrong not in after and after.count(right)==original.count(right)+original.count(wrong)
    assert len(original)==len(after)
assert changed
print('PASS: garrison, filtered city index, world camera, order/cancel, shop entries',changed,'startup choices, specialist durations')

# Full audience pool, including the last eligible ID and no remaining eligible guests.
from test_patch import UC_X86_REG_EIP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EBP, UC_X86_REG_EBX
for eligible in (None,254):
    u=setup();stack=0x13d0000;town=0x1100000;calls=[]
    def guest(uc,pc,size,_):
        sp=uc.reg_read(UC_X86_REG_ESP)
        if pc==0x45046d:uc.reg_write(UC_X86_REG_EAX,0);ret(uc)
        elif pc==0x415370:
            candidate=r(uc,sp+4);calls.append(candidate);out=r(uc,sp+8)
            w(uc,out,candidate);w(uc,out+8,2);uc.reg_write(UC_X86_REG_EAX,1);ret(uc,8)
        elif pc==0x436ee0:
            uc.reg_write(UC_X86_REG_EAX,int(r(uc,sp+4)!=eligible));ret(uc,4)
        elif pc in (0x44f845,0x44f8da):uc.emu_stop()
    for pc in (0x45046d,0x415370,0x436ee0,0x44f845,0x44f8da):u.hook_add(UC_HOOK_CODE,guest,begin=pc,end=pc)
    u.reg_write(UC_X86_REG_EDI,town);u.reg_write(UC_X86_REG_ESP,stack)
    u.emu_start(0x44f7d7,0x450000,count=100000)
    assert u.reg_read(UC_X86_REG_EIP)==(0x44f845 if eligible else 0x44f8da)
    assert calls==list(range(1,255)) and u.reg_read(UC_X86_REG_ESP)==stack
print('PASS: concert reactions terminate even with no available guest')

# Ensure the original city-office frame takes ownership of the exact object.
for vtable in (0x461954,0x462738):
    u=fixture();w(u,PARENT,vtable);stack=0x1140000;frame=0x1141000
    w(u,0x48cc1c,stack);calls=[]
    def board(uc,pc,size,_):
        sp=uc.reg_read(UC_X86_REG_ESP)
        if pc==0x450452:
            assert r(uc,sp+4)==0x54
            uc.reg_write(UC_X86_REG_EAX,frame);ret(uc)
        elif pc==0x426580:
            assert uc.reg_read(UC_X86_REG_ECX)==frame;ret(uc)
        else:
            assert uc.reg_read(UC_X86_REG_ECX)==stack and r(uc,sp+4)==frame and r(uc,frame)==0x462764
            ret(uc,4)
        calls.append(pc)
    for pc in (0x450452,0x426580,0x4438f0):u.hook_add(UC_HOOK_CODE,board,begin=pc,end=pc)
    menu(u,[2,3]);assert calls==[0x450452,0x426580,0x4438f0]
print('PASS: native office save/load frame opens from city and map')

u=fixture()
for amount,answer,expected in ((150500,0,-1),(150500,1,37000),(150500,2,75000),(150500,3,150500),(1000,1,1000),(999,None,-1),(9501,-1,-1)):
    u.data['answers']=[] if answer is None else [answer]
    assert invoke(u,'we_repayment',PARENT,amount)==(expected&0xffffffff)
print('PASS: monthly repayment exact maximum, rounded partial payments, old manual control and cancellation')

# Keyboard entry is confined to the debt selector; change the displayed label and slider together.
u=fixture();dlg=0x1140000;slider=0x1141000;label=0x1142000
for off,value in ((0x50,label),(0x54,slider),(0x5c,150500),(0x60,1000)):w(u,dlg+off,value)
display=[]
def amount_display(uc,pc,size,_):
    sp=uc.reg_read(UC_X86_REG_ESP);arg=r(uc,sp+4)
    if pc==0x40f320:assert uc.reg_read(UC_X86_REG_ECX)==slider;display.append(arg)
    else:assert uc.reg_read(UC_X86_REG_ECX)==label and name(uc,arg)==str(display[-1])
    ret(uc,4)
for pc in (0x40f320,0x40e790):u.hook_add(UC_HOOK_CODE,amount_display,begin=pc,end=pc)
for key,expected in [('1',1000),('5',15000),('9',150000),(chr(8),15000)]:
    assert invoke(u,'we_repayment_digit',dlg,ord(key)) and r(u,dlg+0x64)==expected and display[-1]==expected
assert not invoke(u,'we_repayment_digit',dlg,ord('x'))
print('PASS: numeric debt input, upper bound, Backspace and native slider/text synchronization')

# Route a real physical trade through the new custom city picker; the quote and payout must agree.
from test_expedition_native import ready,state,station,CASH
u=ready();w(u,PARENT+0x50,tp(1));s=state(u);w(u,s+20,r(u,s+20)|16384)
a=army(1);station(u,a,1);w(u,r(u,a+0x34),14)
for city in range(2,74):w(u,tp(city)+0x10,0 if city in (4,5,6) else 1)
before=r(u,CASH[0])
def trade(answers):
    u.data['answers']=answers;u.data['default_answer']=-1
    assert invoke(u,'we_city_services',PARENT)
    assert not u.data['answers']
trade([2,0,0,3,1,1]) # cancel after previewing city 5
assert r(u,CASH[0])==before and ((r(u,s+16)>>5)&511)==0
trade([2,0,0,3,1,0,0]);assert ((r(u,s+16)>>5)&127)==5
distance=sum(abs(r(u,ap(5)+off)-r(u,ap(1)+off)) for off in (0x34,0x38))
price=30000*(120+min(250,distance)//5)//100
assert any('판매 %d'%price in text and '차익 %d'%(price-30000) in text for _,text in u.data['texts'])
assert r(u,CASH[0])==before-30000
w(u,PARENT+0x50,tp(5));trade([0]);assert r(u,CASH[0])==before-30000
station(u,a,5);trade([0]);assert r(u,CASH[0])==before-30000+price
trade([0]);assert r(u,CASH[0])==before-30000+price
print('PASS: custom trade route, preview/cancel, actual carrier required, exact quote and one-time payment')
