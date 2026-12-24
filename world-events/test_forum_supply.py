"""Exercise F7 and the expedition ledger against the linked, owning machine list."""
from test_expedition_native import (
    CASH, G, PARENT, SAVE_BYTES, STOP, UC_HOOK_CODE, UC_X86_REG_EIP, UC_X86_REG_ESP,
    hero, invoke, money, r, ready, ring, state, tp, w,
)

HOME=tp(1)
HEAD=0x1418000
NODES=HEAD+32
WORKSHOP=HOME+0x53000+18*0x300
GOLD=123000
PRICE=(GOLD+100*42+200*19)*13//10

def stock(count):
    u=ready()
    w(u,PARENT+0x50,HOME)
    state(u)
    # Bypass the ordinary fixture's fake machine rewards, keep the native
    # eligibility scan, unlink, and both calls to the heap deallocator.
    u.data['native_export']=True
    units=[HEAD+0x400+0x200*i for i in range(count)]
    for i,m in enumerate(units):
        for off,val in ((4,0x10001+i),(0x4c,1),(0x50,i%2),(0x54,100),(0x58,100),
                        (0xd8,GOLD),(0xdc,42),(0xe0,19)):
            w(u,m+off,val)
        u.mem_write(m+12,f'포룸{i+1}호'.encode('cp949')+b'\0')
    ring(u,HEAD,units,NODES)
    w(u,HOME+0x50a64,HEAD)
    w(u,HOME+0x50a68,count)
    u.frees=[]
    def free(v,pc,size,data):
        # The queue fixture has already returned from the cdecl free.
        v.frees.append(r(v,v.reg_read(UC_X86_REG_ESP)))
    u.hook_add(UC_HOOK_CODE,free,begin=0x4500e6,end=0x4500e6)
    return u,units

def office(u,*answers,ledger=False):
    u.data['selections'].clear()
    u.data['texts'].clear()
    u.data['answers']=[3,2,4,4,*answers,3] if ledger else [2,4,*answers]
    assert invoke(u,'we_router' if ledger else 'we_city_services',PARENT)
    assert not u.data['answers'] and not r(u,G+82*4)&0x80000000
    return u.data['selections']

def round_trip(u,m):
    # Reload this exact custom design through the game's stock save codec.
    u.mem_map(0,4096)  # x86 SEH page used by the stock serializer.
    record,loaded=0x141b000,0x141b800
    for pc,source,dest in ((0x416da0,m,record),(0x416e90,record,loaded)):
        sp=0x13e0000
        for off,value in ((0,STOP),(4,source),(8,dest)):
            w(u,sp+off,value)
        u.reg_write(UC_X86_REG_ESP,sp)
        u.emu_start(pc,STOP,count=100000)
        assert u.reg_read(UC_X86_REG_EIP)==STOP and u.reg_read(UC_X86_REG_ESP)==sp+4
    u.mem_unmap(0,4096)
    return loaded

def snapshot(u):
    return (money(u),r(u,HOME+0x50a68),bytes(u.mem_read(HEAD,0x2000)),
            bytes(u.mem_read(state(u),SAVE_BYTES)),tuple(u.frees))

u,(tank,plane)=stock(2)
tank=round_trip(u,tank)
w(u,NODES+8,tank)
before=snapshot(u)
for choice in ((-1,),(2,),(0,1),(1,-1)):
    menus=office(u,*choice)
    assert '조합 기체 납품' in menus[1][4]
    assert menus[2][:2]==[f'전차 포룸1호 / {PRICE:,}겔더',f'항공기 포룸2호 / {PRICE:,}겔더']
    assert snapshot(u)==before
w(u,PARENT+0x50,tp(2))
u.data['answers']=[0,4]
invoke(u,'we_city_services',PARENT)
assert '교역 안내' in u.data['selections'][-1][4] and snapshot(u)==before
w(u,PARENT+0x50,HOME)
wallet=money(u)
w(u,CASH[0],2000000001-PRICE)
full=snapshot(u)
office(u,0,0)
assert snapshot(u)==full and '한도' in u.data['texts'][-1][1]
w(u,CASH[0],wallet[0])
print('PASS close, cancel, remote city and cash limit leave inventory, ledger and money intact')

office(u,0,0)
assert u.frees==[tank,NODES] and money(u)==(wallet[0]+PRICE,*wallet[1:])
assert r(u,HOME+0x50a68)==1 and r(u,HEAD)==r(u,HEAD+4)==NODES+16
assert r(u,NODES+16)==r(u,NODES+20)==HEAD and r(u,NODES+24)==plane
assert u.data['texts'][-1][0]=='납품 완료'
menus=office(u,0,0,ledger=True)
assert '교역소' in menus[2][4] and '조합 기체 납품' in menus[3][4]
assert u.frees==[tank,NODES,plane,NODES+16] and money(u)==(wallet[0]+2*PRICE,*wallet[1:])
assert r(u,HOME+0x50a68)==0 and r(u,HEAD)==r(u,HEAD+4)==HEAD
assert bytes(u.mem_read(state(u),SAVE_BYTES))==before[3]
empty=snapshot(u)
assert len(office(u))==2 and snapshot(u)==empty
assert len(office(u,ledger=True))==5 and snapshot(u)==empty
print('PASS F7 restored custom tank and F8 aircraft each release one machine and node, no resale')

u,units=stock(10)
for m,(offset,value) in zip(units,((4,13),(0x4c,0),(0,1),(0x8c,hero(1)),(0x90,hero(2)),
                                   (0x54,99),(0x50,2),(0xdc,100001),(0xe0,100001))):
    w(u,m+offset,value)
# A queued repair is not eligible even when HP already equals the maximum.
w(u,WORKSHOP+0x38,5)
w(u,WORKSHOP+0x250+4*32,1)
w(u,WORKSHOP+0x26c+4*32,units[-1])
before=snapshot(u)
assert len(office(u))==2 and snapshot(u)==before
w(u,WORKSHOP+0x250+4*32,0)
assert office(u,-1)[2]==[f'항공기 포룸10호 / {PRICE:,}겔더','닫기']
w(u,HOME+0x50a68,9)
before=snapshot(u)
assert len(office(u))==2 and snapshot(u)==before
print('PASS stock, unfinished, deployed, crewed, damaged, repair queue, bad model, costs and count blocked')

u,units=stock(5)
w(u,units[-1]+4,r(u,units[3]+4))  # Two instances of one design.
before=snapshot(u)
assert office(u,3,1)[3]==[f'항공기 포룸4호 / {PRICE:,}겔더','닫기'] and snapshot(u)==before
w(u,CASH[0],2000000000-PRICE)
office(u,3,0,0)
assert u.frees==[units[3],NODES+48] and r(u,CASH[0])==2000000000
assert r(u,NODES+32)==NODES+64 and r(u,NODES+68)==NODES+32
assert '포룸5호' in office(u,3,-1)[3][0]
print('PASS page two, duplicate design IDs, exact cash ceiling, intact adjacent nodes')

# The confirmation callback may run other game logic before the handover.
for offset,value in ((0xd8,GOLD+1),(0x8c,hero(2))):
    u,(tank,)=stock(1)
    wallet=money(u)
    def reassign(labels):
        assert '납품 확정' in labels[0]
        w(u,tank+offset,value)
        return 0
    u.data['answer_for']=reassign
    office(u,0)
    assert r(u,tank+offset)==value and not u.frees and money(u)==wallet
    assert r(u,HOME+0x50a68)==1 and r(u,NODES+8)==tank
print('PASS price and crew are checked again after confirmation')
