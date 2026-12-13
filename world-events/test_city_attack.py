from test_patch import *
for i in range(15):
 u=setup()
 sp=0x13e0000
 u.reg_write(UC_X86_REG_ESP,sp)
 u.reg_write(UC_X86_REG_EBP,i)
 u.reg_write(UC_X86_REG_EAX,1)
 u.reg_write(UC_X86_REG_EBX,0x1100000)
 u.emu_start(0x41b363,0x41b484,count=6)
 assert u.reg_read(UC_X86_REG_EIP)==0x41b484
 assert u.reg_read(UC_X86_REG_EBP)==i+1
 assert u.reg_read(UC_X86_REG_EBX)==0x1100000 and u.reg_read(UC_X86_REG_ESP)==sp
print('PASS 15 attacking slots')
