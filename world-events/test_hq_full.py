from pathlib import Path
exec(Path('test_quest_convenience.py').read_text(encoding='utf8').split('for state in [0,1,2,3,4]')[0])
for id in (63,65,66,67,69,71):
 for kind in (0,2):
  u=fixture();enemy=0x1190000
  for a,v in [(TOWN+4,id),(TOWN+8,id-51),(TOWN+0x10,7),(TOWN+0x50654,enemy),(enemy,id-51),(enemy+8,TOWN),(enemy+0x14,1),(enemy+0x1c,20),(enemy+0x18,kind),(CITY+0x14,1),(ARMY+8,0)]:w(u,a,v)
  u.reg_write(UC_X86_REG_EBX,CITY);u.reg_write(UC_X86_REG_EDI,ACTOR);u.reg_write(UC_X86_REG_ESI,FRAME)
  for j in range(1,9):
   e=enemy+j*0x6000
   for a,v in [(TOWN+0x50654+4*j,e),(e,id-51),(e+8,TOWN),(e+0x14,j+1),(e+0x1c,80)]:w(u,a,v)
  trace=[]
  def stub(u,a,n,d):
   trace.append(a)
   if a==0x442a20:ret(u,12)
   if a==0x450452:u.reg_write(UC_X86_REG_EAX,0x1200000);ret(u)
   if a in (0x4393a0,0x421050):u.emu_stop()
  u.hook_add(UC_HOOK_CODE,stub)
  u.emu_start(0x41b28f,0x41b61f,count=30000)
  assert u.reg_read(UC_X86_REG_EIP)==0x4393a0,(id,kind,trace[-6:])
  assert r(u,u.reg_read(UC_X86_REG_ESP)+8)==enemy
print('PASS 6 headquarters x ground and air')
