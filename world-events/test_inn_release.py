"""Released companies in the stock tavern, including all six seats occupied."""
from test_officer_legacy import *

ui=0x13aa000
head=ui+0x200
wallet=ui+0x900
actor=ui+0x1000

def room():
    u=ready()
    u.mem_map(CM,0x60000)
    w(u,0x4880e8,CM);w(u,CM,278);w(u,CM+4,ROWS)
    u.mem_write(ROWS,bytes(loader.mem_read(ROWS,278*0x4e4)))
    w(u,ui+0x50,tp(1));w(u,ui+0xac,head);w(u,head,head);w(u,head+4,head)
    w(u,ui+0xa0,wallet);w(u,wallet+0xa4,3000000);w(u,CASH[0],0)
    return u,state(u)

test,s=room()
day=r(test,HOURS)//24
w(test,s+428,0xffffffff) # in prison
w(test,s+432,day)        # expired
w(test,s+436,day+90)     # just released
w(test,s+440,day+90)     # already signed
w(test,s+460,8)
w(test,ui+0x50,tp(25))
assert not invoke(test,'we_inn_roster',ui)
invoke(test,'we_inn_seat',ui)
assert not r(test,ui+0x90)
w(test,ui+0x50,tp(1))
sp=0x13e0000
test.reg_write(UC_X86_REG_ESP,sp)
test.reg_write(UC_X86_REG_ESI,ui)
test.emu_start(0x42c6f9,0x42c6fe,count=100000)
assert test.reg_read(UC_X86_REG_EIP)==0x42c6fe and test.reg_read(UC_X86_REG_ESP)==sp-4
p=r(test,ui+0x90)
assert r(test,p)==271 and 256<=r(test,r(test,ui+0x94))<=268
invoke(test,'we_inn_seat',ui)
assert r(test,ui+0xb0)==3
test.data['answers']=[0]
test.reg_write(UC_X86_REG_ESP,sp)
test.reg_write(UC_X86_REG_ESI,p)
test.reg_write(UC_X86_REG_EDI,ui)
test.emu_start(0x42cb41,0x42cc45,count=100000)
assert test.reg_read(UC_X86_REG_EIP)==0x42cc45 and test.reg_read(UC_X86_REG_ESP)==sp+4
assert r(test,s+460)==12 and r(test,s+436)==0 and r(test,wallet+0xa4)==2700000
assert not invoke(test,'we_inn_roster',ui)
invoke(test,'we_inn_sign',ui,p)
assert r(test,wallet+0xa4)==2700000 and r(test,r(test,r(test,MASTERS+4)+8))==271
print('PASS released captain before Forum officers, prison/expiry/duplicate/other-city filters')

test,s=room()
for i in range(8):w(test,s+428+i*4,day+90)
for i in range(6):w(test,ui+0x88+i*4,HEROES+i*0x500)
w(test,ui+0x60,6)
seats=values(test,ui+0x88,6)
invoke(test,'we_inn_seat',ui)
assert seats==values(test,ui+0x88,6) and not r(test,ui+0xb0)
test.data['answers']=[0]
assert not invoke(test,'we_inn_roster',ui) # native orders
test.data['answers']=[1,0,1]
assert invoke(test,'we_inn_roster',ui) and not r(test,s+460)
w(test,wallet+0xa4,1)
test.data['answers']=[1,0,0]
assert invoke(test,'we_inn_roster',ui) and not r(test,s+460) and r(test,wallet+0xa4)==1
w(test,wallet+0xa4,3000000)
test.data['answers']=[1,3,3,1,0]
test.mem_map(0,4096)  # Win32 exception chain at fs:0, as in test_tavern_bartender.
test.reg_write(UC_X86_REG_ECX,ui)
invoke(test,0x42c140,0x3f5,1,actor)
assert not test.data['answers'] and r(test,s+460)==128 and not r(test,s+456)
assert not r(test,head+0x4f0) and not r(test,wallet+0xa4) and not r(test,CASH[0])
assert r(test,r(test,r(test,MASTERS+4)+8))==276 and seats==values(test,ui+0x88,6)
print('PASS full room, native bartender click, all pages, cancel, cash shortage and wallet debit')
