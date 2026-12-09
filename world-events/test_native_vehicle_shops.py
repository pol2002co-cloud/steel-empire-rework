"""Exercise the actual merchant inventory, left list, basket and payment handlers."""
from test_expedition_native import ready, state, army, tp, r, w, ret, CASH, PARENT, invoke
from test_patch import ROOT, UC_HOOK_CODE, UC_X86_REG_EIP, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP
from event_decode import decode_script
import struct

models = (ROOT / 'extracted/Data.pak/machine.dat').read_bytes()
towns = (ROOT / 'extracted/Data.pak/town.dat').read_bytes()
def title(data, offset):
    return data[offset:offset+32].split(bytes(1))[0].decode('cp949')
names = {title(models,4+240*(i-1)):i for i in (*range(1,17),22,23,24)}
catalog = {}
for city in range(1,74):
    script = ROOT / 'extracted/patch102.pak' / (title(towns,4+(city-1)*516)+'.cmp')
    if not script.is_file():continue
    kind = None
    for row in decode_script(script):
        entry=row['text']
        if entry.startswith('InitMarket('):
            kind={'InitMarket(4)':0,'InitMarket(5)':1}.get(entry)
            if kind is not None:catalog.setdefault((city,kind),set())
        elif entry=='OpenMarket()':kind=None
        elif kind is not None and entry.startswith("AppendSellItem('"):
            catalog[city,kind].add(names[entry[16:-2]])
assert len({city for city,kind in catalog})==23
branches={53:{13,14,16},3:{6,7,9,11},30:{8,10,12,15},26:{1,2,23},9:{3,4,5},57:{22,24}}
u=ready()
saved=state(u)
base=0x1510000;u.mem_map(base,0x20000)
shop,owner,head,basket,depot,left,right,manager,records=(base+x for x in (0,0x100,0x500,0x600,0x700,0x800,0xa00,0xb00,0x1100))
sp=0x13dc000;stop=0x5ff000
def segment(start,end):
    u.emu_start(start,end,count=3000000)
    assert u.reg_read(UC_X86_REG_EIP)==end,hex(u.reg_read(UC_X86_REG_EIP))
def call(pc,*args):
    w(u,sp,stop)
    for i,v in enumerate(args,1):w(u,sp+4*i,v)
    u.reg_write(UC_X86_REG_ECX,shop);u.reg_write(UC_X86_REG_ESP,sp)
    segment(pc,stop)
    assert u.reg_read(UC_X86_REG_ESP)==sp+4+4*len(args)
def ring(head):
    w(u,head,head);w(u,head+4,head)
w(u,0x4880f0,manager);w(u,manager,24);w(u,manager+4,records)
for i in range(1,25):
    src=4+(i-1)*240;record=records+(i-1)*0x1a8
    w(u,record+4,i);u.mem_write(record+0xc,models[src:src+32])
    w(u,record+0xe4,struct.unpack_from('<I',models,src+0x60)[0])
w(u,owner,PARENT);w(u,owner+4,shop);w(u,shop+0x74,left);w(u,shop+0x7c,right)
w(u,shop+0x5c,head);w(u,shop+0x68,basket);w(u,shop+0x44,army(1));w(u,right+0x2c,right+0x90)
w(u,tp(1)+0x50a70,depot);ring(depot)
displayed=[]
def ui(uc,pc,size,_):
    stack=uc.reg_read(UC_X86_REG_ESP)
    if pc==0x4101a0:
        if uc.reg_read(UC_X86_REG_ECX)==left:displayed.append(r(uc,stack+4))
        ret(uc,16)
    elif pc==0x410380:ret(uc)
    elif pc==0x442a20:ret(uc,12)
    elif pc==0x426530:ret(uc,12)
for pc in (0x4101a0,0x410380,0x442a20,0x426530):u.hook_add(UC_HOOK_CODE,ui,begin=pc,end=pc)

def refresh():
    u.reg_write(UC_X86_REG_ESI,owner);u.reg_write(UC_X86_REG_ESP,sp)
    segment(0x44bc18,0x44bc1f)
    displayed.clear()
    u.reg_write(UC_X86_REG_ESI,shop);u.reg_write(UC_X86_REG_EBX,0);u.reg_write(UC_X86_REG_ESP,sp)
    segment(0x42a40b,0x42a431)
    ids=[r(u,ptr+4) for ptr in displayed]
    assert len(set(ids))==len(ids)==r(u,shop+0x60)
    return set(ids)

for unlocked in (False,True):
    w(u,saved+12,7 if unlocked else 0);w(u,saved+20,16 if unlocked else 0)
    for (city,kind),authored in catalog.items():
        u.simple_queue['next_heap']=0x1425000
        ring(head);ring(basket);w(u,shop+0x60,0);w(u,shop+0x6c,0);w(u,shop+0x54,0)
        w(u,shop,0x462380 if kind else 0x462354);w(u,PARENT+0x50,tp(city))
        for i in sorted(authored):call(0x42a820,records+(i-1)*0x1a8+0xc)
        starter=4 if kind else 6
        extra={i for i in branches.get(city,()) if struct.unpack_from('<I',models,4+(i-1)*240+32)[0]==kind}
        expected=({starter}|authored|extra) if unlocked else ({starter}|authored)
        assert refresh()==expected,(city,kind,expected,displayed)
        assert refresh()==expected,'reopening duplicated stock'
        if not unlocked and (city,kind) in ((3,0),(9,1)):
            article=displayed[0];price=r(u,article+0xe4);gold=r(u,CASH[0])
            w(u,CASH[0],price-1);call(0x42a5d0,1002,1001,article)
            assert r(u,shop+0x6c)==0
            w(u,CASH[0],gold);call(0x42a5d0,1002,1001,article)
            assert r(u,shop+0x6c)==1 and r(u,shop+0x54)==price
            ring(depot);w(u,tp(1)+0x50a74,0)
            call(0x42a5d0,1000,0,0)
            assert r(u,CASH[0])==gold-price and r(u,shop+0x6c)==0
            assert r(u,tp(1)+0x50a74)==1 and r(u,r(u,depot)+0x10)==r(u,article+4) and r(u,r(u,depot)+8)==1
            call(0x42a5d0,1000,0,0);assert r(u,CASH[0])==gold-price
# The separate HQ dealer must expose all five machines including the fifth on page two.
w(u,PARENT+0x50,tp(67));w(u,saved+12,7);w(u,saved+20,16)
u.data['answers']=[3,4,0,0];prior=len(u.data['grants'])
assert invoke(u,'we_city_services',PARENT) and not u.data['answers']
assert u.data['grants'][prior:]==[('give_machine',(tp(1),12))]
for city in (63,65,66,67,69,71):
    w(u,saved+12,0);w(u,saved+20,0)
    assert invoke(u,'we_market_allowed',tp(city),6 if city in (63,66,67) else 4)
print(f'PASS {len(catalog)} original vehicle/air shop menus across 23 cities; locked/unlocked stock, reopen, left-list display, native basket, charge and depot delivery')

# Local F7 uses the same ordinary town catalog and charges the original retail price.
for city,kind in catalog:
    if len(catalog[city,kind]) != 1:continue
    w(u,PARENT+0x50,tp(city));w(u,saved+12,7);w(u,saved+20,16)
    before=len(u.data['grants']);gold=5000000;w(u,CASH[0],gold)
    u.data['answers']=[3,0,0];invoke(u,'we_city_services',PARENT)
    if len(u.data['grants'])==before:continue
    machine=u.data['grants'][-1][1][1]
    assert machine in catalog.get((city,0),set())|catalog.get((city,1),set())
    price=struct.unpack_from('<I',models,4+(machine-1)*240+0x60)[0]
    assert r(u,CASH[0])==gold-price
    print('PASS ordinary city F7 payment and depot delivery',city,machine,price)
    break
else:raise AssertionError('no local sale exercised')