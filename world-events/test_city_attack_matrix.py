"""v0.29.2 city attack regression. Run in the developer test directory.
Mocks town capacity, message dismissal and allocation. Stops before the battle constructor.
"""
from test_patch import *
from pathlib import Path

# Load only the shared fixture definitions from the legacy suite.
source = Path(__file__).with_name("test_quest_convenience.py").read_text(encoding="utf8")
prefix, marker, _ = source.partition("for state in [0,1,2,3,4]")
assert marker and "def fixture(" in prefix
exec(prefix)
for slot in range(15):
 for faction in [12,14,15,16,18,20]:
  for kind in [0,1,2,3]:
   u=fixture([(1,0,capital,2)]);enemy=0x1190000
   for a,v in [(TOWN+0x50654,0),(TOWN+0x50654+slot*4,enemy),(enemy,faction),(enemy+0x14,1),(enemy+0x1c,20),(CITY+0x14,1),(ARMY+0x18,kind)]:w(u,a,v)
   u.reg_write(UC_X86_REG_EBX,CITY);u.reg_write(UC_X86_REG_EDI,ACTOR);u.reg_write(UC_X86_REG_ESI,FRAME)
   def stub(u,a,n,d):
    if a==0x4381a0:u.reg_write(UC_X86_REG_EAX,1);ret(u,4)
    if a==0x442a20:ret(u,12)
    if a==0x450452:u.reg_write(UC_X86_REG_EAX,0x1200000);ret(u)
    if a==0x4393a0:u.emu_stop()
   u.hook_add(UC_HOOK_CODE,stub)
   u.emu_start(0x41b28f,0x41b61f,count=30000)
   pc=u.reg_read(UC_X86_REG_EIP);sp=u.reg_read(UC_X86_REG_ESP)
   assert pc==(0x41b61f if kind==3 else 0x4393a0),(slot,faction,kind,hex(pc))
   if kind!=3:assert [r(u,sp+i*4) for i in range(1,6)]==[ARMY,enemy,TOWN,3,1]
print('PASS 360 attacker / town / defender transitions')
