from test_patch import *
for valid in (False,True):
 u=setup();obj=0x1010000;u.reg_write(UC_X86_REG_EDI,obj)
 for off,v in [(0x814,0x1020000 if valid else 0),(0x808,2048),(0x824,0x1030000),(0x828,0x1040000)]:w(u,obj+off,v)
 end=0x4077bf if valid else 0x407a33
 u.emu_start(0x4077b9,end,count=30);assert u.reg_read(UC_X86_REG_EIP)==end
assert pe.get_data(0x3c8ae,6)==bytes.fromhex('39ae d8010000') or pe.get_data(0x3c8ae,2)==bytes.fromhex('39ae')
print('PASS render guards and skip removal')

