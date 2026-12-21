from test_battle_speed import *
for speed in (0,1,6,10,256):
 u=setup(); hud=0x1010000;surf=0x1020000
 w(u,0x48ed68,speed);w(u,hud+12,640);w(u,hud+20,surf)
 u.reg_write(UC_X86_REG_ESI,hud);u.reg_write(UC_X86_REG_ECX,surf);calls=[]
 def draw(u,pc,n,data):
  sp=u.reg_read(UC_X86_REG_ESP)
  if pc==0x403bd0:
   assert [r(u,sp+i) for i in (4,8)]==[592 if speed==256 else 608,8]
   label=b'SKIP' if speed==256 else ('x%d'%(speed or 1)).encode()
   assert bytes(u.mem_read(r(u,sp+12),len(label)+1))==label+b'\0'
   calls.append(pc);ret(u,12)
  elif pc==0x403a90:calls.append(pc);ret(u)
 u.hook_add(UC_HOOK_CODE,draw);u.emu_start(0x43ccd0,0x43ccd5,count=60)
 assert len(calls)==2
from test_caranto_arrival import *
u=fixture();w(u,TOWN+4,40);enemy=0x11c0000
w(u,enemy,8);w(u,TOWN+0x50654,enemy);w(u,TOWN+0x50658,ARMY)
for number,expected in [(0,ARMY),(1,0),(2,ARMY),(10,0)]:
 assert call(u,'0x438ea0',[number],TOWN)==expected
for site,reg1,reg2,stop in [(0x425214,UC_X86_REG_EAX,UC_X86_REG_ECX,0x42522d),(0x423874,UC_X86_REG_EAX,UC_X86_REG_ECX,0x42388d)]:
 u.reg_write(reg1,0x50654);u.reg_write(reg2,TOWN)
 u.emu_start(site,stop,count=12);assert u.reg_read(UC_X86_REG_EIP)==stop
print('PASS speed HUD and mixed Caranto roster')
