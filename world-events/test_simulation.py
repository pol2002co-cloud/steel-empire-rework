from test_frontier import *
def orders(u,*seq):
 u.data['default_answer']=-1
 u.data['answers']=[4,3,0,*seq]
 invoke(u,'we_city_services',PARENT)
 assert not u.data['answers'],(u.data['answers'],u.data['selections'][-4:])
def east(u,*seq):
 u.data['default_answer']=-1
 u.data['answers']=[3,0,4,*seq]
 invoke(u,'we_router',PARENT)
 assert not u.data['answers'],(u.data['answers'],u.data['selections'][-3:])

def dojo():
 u=ready(heroes=1,generics=0)
 ptr=state(u)
 w(u,ptr+988,5);w(u,CASH[0],200000)
 p=u.exp_heroes[0];w(u,p+0xb4,1)
 east(u,4)
 assert r(u,p+0x44)==8 and r(u,CASH[0])==200000
 w(u,p+0xb4,0)
 east(u,4,0,1)
 assert r(u,p+0x44)==8
 east(u,4,0,0)
 assert r(u,p)==30 and r(u,p+0x38)==14 and r(u,p+0x44)==16384 and r(u,p+0x48)==20 and r(u,CASH[0])==0
 assert not r(u,p+0xb4)
 print('PASS dojo signed officer, equipment/cancel and fee checks')
 w(u,p+0x48,99)
 u.mem_map(CM,0x60000);w(u,0x4880e8,CM);w(u,CM,278);w(u,CM+4,ROWS)
 u.mem_write(ROWS,bytes(loader.mem_read(ROWS,278*0x4e4)))
 w(u,ptr+988,0)
 assert not invoke(u,'we_legacy_apply',p,14)
 w(u,ptr+988,5)
 assert invoke(u,'we_legacy_apply',p,14)
 assert r(u,p)==30 and r(u,p+0x38)==14 and r(u,p+0x48)==1 and r(u,p+0x44)==16384
 assert r(u,p+0x64)>r(u,ROWS+4*0x4e4+0x64)
 print('PASS gated samurai prestige')
 u=ready(heroes=0,generics=1)
 ptr=state(u);w(u,ptr+988,5);w(u,CASH[0],200000)
 p=u.exp_generics[0];person(u,p,2,1,2,20,30)
 east(u,4,0,0)
 assert r(u,p+0x44)==16384 and r(u,p)==278 and r(u,p+0x38)==14
 print('PASS reserve soldier training')
dojo()

def travel():
 u=ready();ptr=state(u);w(u,CASH[0],400000)
 for city in range(2,63):w(u,tp(city)+8,1)
 for city in (25,26,27):
  w(u,tp(city)+8,3);w(u,tp(city)+0x10,0)
 w(u,PARENT+0x50,tp(25))
 orders(u,2,3,0,0)
 assert r(u,ptr+632)==25
 orders(u,2,3,0,3,1,0)
 assert r(u,ptr+632)==25 and r(u,ptr+1012)>>8==27
 shift(u,9);invoke(u,'we_tick',PARENT)
 assert r(u,ptr+632)==27 and r(u,ptr+1012)==25 and r(u,ptr+696)==18000
 orders(u,2,3,0,3,1,0)
 w(u,tp(26)+0x10,1)
 shift(u,9);invoke(u,'we_tick',PARENT)
 assert r(u,ptr+632)==25 and r(u,ptr+1012)==27 and r(u,ptr+696)==36000
 print('PASS transport orders, preserved current leg, unsafe reroute')
travel()

def map_click():
 u=ready();ptr=state(u)
 panel=0x13b0000;camera=panel+0x400;event=panel+0x800
 for addr,val in [(panel,0x461954),(panel+12,640),(panel+16,480),(panel+0x38,camera),(ptr+620,2),(ptr+652,r(u,HOURS)//24+12),(ptr+1000,1),(ap(1)+0x34,2),(ap(2)+0x34,10),(ap(1)+0x38,3),(ap(2)+0x38,3),(ptr+460,255),(event,76),(event+4,152)]:w(u,addr,val)
 assert not invoke(u,'we_party_pick',panel,event)
 w(u,event+0x14,2)
 w(u,camera+8,32)
 assert not invoke(u,'we_party_pick',panel,event)
 w(u,event,44)
 u.data['answers']=[2]
 sp=0x13ee000;end=0x5ff000
 w(u,sp,end);w(u,sp+4,event)
 u.reg_write(UC_X86_REG_ECX,panel);u.reg_write(UC_X86_REG_ESP,sp)
 u.emu_start(0x41bdd0,end,count=200000)
 assert u.reg_read(UC_X86_REG_EIP)==end and u.reg_read(UC_X86_REG_ESP)==sp+8
 assert not u.data['answers'] and not (r(u,G+82*4)&0x80000000)
 print("PASS world click, camera translation, modal return and stack")
map_click()
