"""Post-siege character lookup: a surviving army may have no leader."""
from pathlib import Path
import struct,pefile,unicorn as uc
from unicorn.x86_const import *
u=uc.Uc(uc.UC_ARCH_X86,uc.UC_MODE_32)
u.mem_map(0x400000,0x240000)
u.mem_write(0x400000,pefile.PE(str(Path(__file__).parent/'package/SteelEmpire.exe')).get_memory_mapped_image())
town=0x900000;slots=town+0x50654;army=0x960000;hero=0x970000;sp=0x980000
u.mem_map(town,0x90000)
def w(p,x):u.mem_write(p,struct.pack('<I',x))
w(hero,14);w(army+0x134,hero)
for pc,n in [(0x44aaa5+5,15),(0x438e50,9)]:
 for hole in range(n):
  for match in (-1,0,n-1):
   u.mem_write(slots,bytes(60));w(slots+4*hole,army)
   if match>=0 and match!=hole:w(slots+4*match,army+256)
   w(sp,0x5ff000);w(sp+4,0)
   u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(UC_X86_REG_EAX,town);u.reg_write(UC_X86_REG_ECX,town)
   u.emu_start(pc,0x5ff000 if n==15 or match in (-1,hole) else 0x438e7c,count=900)
   if n==15 or match in (-1,hole):
    assert u.reg_read(UC_X86_REG_ESP)==sp+8 and u.reg_read(UC_X86_REG_EAX)==int(match not in (-1,hole))
   else:assert u.reg_read(UC_X86_REG_EIP)==0x438e7c and u.reg_read(UC_X86_REG_EAX)==match
print('PASS 72 siege lookup cases')