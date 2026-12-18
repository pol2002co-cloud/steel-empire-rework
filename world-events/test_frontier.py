from test_officer_legacy import *
from officer_art import GUEST_JOBS
for i,job in enumerate(GUEST_JOBS):
    row=ROWS+(268+i)*0x4e4
    assert r(loader,row)==269+i and r(loader,row+0x38)==job
    assert r(loader,row+0x48)==20+i*10

for i in range(8):
    test=ready(heroes=0,generics=0)
    ptr=state(test)
    w(test,CASH[0],0)
    w(test,ptr+468,i+1)
    w(test,ptr+392,1)
    w(test,ptr+SAVE_BYTES+7*4,1)
    # Simulate the restored native battle marker through the same runtime layout.
    w(test,G+81*4,3)
    invoke(test,'we_test_progress')
    assert r(test,ptr+428+4*i)==0xffffffff and r(test,ptr+1316)==1<<i
    assert r(test,ptr+464)==1<<i
    grant=r(test,CASH[0])
    assert grant==(50000,100000,200000,350000,500000,750000,1000000,1500000)[i]
    invoke(test,'we_test_progress')
    assert r(test,CASH[0])==grant
print('PASS 8 guest rows and single reward settlements')

for i,inn in enumerate((25,26,27,20,41,52,40,27)):
    ptr=state(u)
    w(u,ptr+428+4*i,r(u,HOURS)//24+90)
    w(u,PARENT+0x50,tp(inn))
    w(u,CASH[0],5000000)
    u.data['answers']=[4,1]+[3]*(i//3)+[i%3,0]
    invoke(u,'we_city_services',PARENT)
    assert r(u,ptr+460)&(1<<i),(i,u.data['answers'],u.data['texts'][-2:])
    assert r(u,r(u,MASTERS+4)+8) and r(u,r(u,r(u,MASTERS+4)+8))==269+i
print("PASS local contract menus and all eight signings")
for i,gold in enumerate((1500000,500000,1000000,5000000)):
    test=ready()
    ptr=state(test)
    w(test,CASH[0],0)
    w(test,ptr+340,3+i)
    w(test,ptr+392,1)
    w(test,ptr+SAVE_BYTES+28,1)
    w(test,G+81*4,3)
    invoke(test,'we_test_progress')
    assert r(test,CASH[0])==gold and r(test,ptr+400)==1<<i
    assert not r(test,ptr+340)
print("PASS four boss payouts")
test=ready()
ptr=state(test)
w(test,G+94*4,0x43504e31)
w(test,G+96*4,4)
w(test,ptr+548+8,1)
assert invoke(test,"we_guard_post",tp(66))==1
assert not invoke(test,"we_guard_post",tp(65))
w(test,G+96*4,0)
assert not invoke(test,"we_guard_post",tp(66))
print("PASS militia control and lost territory")

test=ready()
ptr=state(test)
w(test,PARENT+0x50,tp(1))
building=0x13aa000
for off,val in ((4,tp(1)),(8,1),(12,19)):w(test,building+off,val)
machine=0x1418000
head=machine+0x400
ring(test,head,[machine],head+16)
w(test,tp(1)+0x50a64,head)
w(test,tp(1)+0x50a68,1)
test.mem_write(machine+12,b'GOBLIN MK2\0')
for off,val in ((4,6),(0x54,900),(0x58,1000),(0x5c,100),(0x6c,100)):w(test,machine+off,val)
w(test,CASH[0],1000000)
test.data['default_answer']=-1
test.data['answers']=[1,0,0]
assert invoke(test,'we_building_services',PARENT,building)
assert values(test,machine+0x54,3)==[950,1050,103]
assert r(test,machine+40)==0x52574b01 and r(test,CASH[0])==950000
print("PASS workshop cost, HP, attack, upgrade marker")
w(test,ptr+340,4)
w(test,ptr+344,25)
w(test,ptr+348,60)
w(test,ptr+604,5)
w(test,ptr+608,26)
w(test,ptr+612,75)
w(test,ptr+392,1)
w(test,ptr+SAVE_BYTES+28,1)
w(test,G+81*4,3)
invoke(test,'we_tick',PARENT)
assert values(test,ptr+340,3)==[5,26,75] and not r(test,ptr+604)
print("PASS independent second boss after victory")

test=ready()
ptr=state(test)
w(test,PARENT+0x50,tp(1))
for off,val in ((4,tp(1)),(8,1),(12,17)):w(test,building+off,val)
test.data['native_facilities']=False
test.data['default_answer']=-1
test.data['answers']=[1,1,0,0]
w(test,CASH[0],500000)
assert invoke(test,'we_building_services',PARENT,building)
assert r(test,CASH[0])==400000 and r(test,ptr+540)==1
shift(test,5)
invoke(test,'we_tick',PARENT)
assert r(test,ptr+492)==1 and not r(test,ptr+540)
print('PASS research building, fee and completion')

test=ready()
ptr=state(test)
w(test,CASH[0],600000)
w(test,PARENT+0x50,tp(25))
w(test,tp(25)+8,3)
w(test,tp(25)+0x10,0)
test.data['default_answer']=-1
def local_menu(options):
    test.data['answers']=[4,3,0]+options
    invoke(test,'we_city_services',PARENT)
    assert not test.data['answers']
local_menu([2,3,0,0])
assert r(test,ptr+620+12)>0 and r(test,CASH[0])==400000
shift(test,9)
invoke(test,'we_tick',PARENT)
assert r(test,ptr+684+12)==18000
before=r(test,CASH[0])
local_menu([2,3,0,1])
local_menu([2,3,0,1])
assert r(test,CASH[0])==before+18000
print('PASS independent transport hire, trip and single collection')
w(test,ptr+968,25)
w(test,ptr+972,r(test,HOURS)//24+7)
w(test,ptr+976,1)
w(test,ptr+SAVE_BYTES+28,1)
w(test,G+81*4,3)
invoke(test,'we_test_progress')
assert not r(test,ptr+968) and r(test,ptr+472)==2
print('PASS defense settlement')
for outcome,expected in ((3,4),(1,2)):
    test=ready()
    ptr=state(test)
    w(test,ptr+988,3)
    w(test,ptr+392,1)
    w(test,ptr+SAVE_BYTES+28,1)
    w(test,G+81*4,outcome)
    invoke(test,'we_test_progress')
    assert r(test,ptr+988)==expected
    assert r(test,ptr+992)==r(test,HOURS)//24+(15 if expected==2 else 0)
    assert not r(test,ptr+392)
print('PASS east trial victory and retry')
test=ready(level=55)
ptr=state(test)
shift(test,100)
w(test,ptr+984,3)
w(test,CASH[0],1000000)
test.data['answers']=[3,0,4,0,3]
invoke(test,'we_router',PARENT)
assert r(test,ptr+988)==1 and r(test,CASH[0])==850000, test.data['texts'][-3:]
assert r(test,ptr+992)==r(test,HOURS)//24+15
print('PASS east search unlock')
test.mem_map(CM,0x60000)
w(test,0x4880e8,CM);w(test,CM,278);w(test,CM+4,ROWS)
test.mem_write(ROWS,bytes(loader.mem_read(ROWS,278*0x4e4)))
im=CM+0x58000
w(test,0x4880ec,im);w(test,im,83);w(test,im+4,im+8)
w(test,im+8+82*0x10c,83)
w(test,ptr+988,4)
test.data['answers']=[3,0,4,3]
invoke(test,'we_router',PARENT)
p=r(test,r(test,MASTERS+4)+8)
assert r(test,p+0x38)==14,r(test,p+0x38)
assert r(test,p)==277 and r(test,p+0xb4)==83 and r(test,ptr+988)==5 and r(test,CASH[0])==1150000
test.data['answers']=[3,0,4,0,0,3]
invoke(test,'we_router',PARENT)
assert r(test,ptr+996)==1 and r(test,CASH[0])==650000
print('PASS east hire with sword and first skill')
