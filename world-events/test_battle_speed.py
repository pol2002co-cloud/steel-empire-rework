from test_patch import *
def run(key, saved=0, stop=False):
 u=setup();board=0x1010000;w(u,0x48ed68,saved);u.reg_write(UC_X86_REG_ESI,board)
 w(u,0x460194,0x510010);calls=[];updates=[];action_passes=[]
 unit=0x1020000;vt=0x1030000
 w(u,board+0x228,unit);w(u,unit,vt);w(u,vt+0x10,0x510100);w(u,board+0x588,0x1040000)
 def intercept(u,pc,size,data):
  if pc==0x510010:
   u.reg_write(UC_X86_REG_EAX,32768 if r(u,u.reg_read(UC_X86_REG_ESP)+4)==key else 0);ret(u,4)
  if pc==0x43a9d0:action_passes.append(pc)
  if pc in (0x510100,0x442230):updates.append(pc);ret(u)
  if pc==0x43c59b:
   calls.append(pc)
   if stop:w(u,board+0x1d8,6)
 u.hook_add(UC_HOOK_CODE,intercept)
 sp=u.reg_read(UC_X86_REG_ESP)
 u.emu_start(0x43c595,0x43c627,count=120000)
 assert u.reg_read(UC_X86_REG_EIP)==0x43c627 and sp==u.reg_read(UC_X86_REG_ESP)
 assert len(action_passes)==len(calls)-1  # first pass occurs before the hook
 assert updates==[0x510100,0x442230]*len(calls)
 return len(calls)
assert [run(k) for k in (0,0x71,0x72,0x73)]==[1,1,6,10]
assert run(0,10)==10 and run(0x71,10)==1 and run(0,10,True)==1
for valid in (False,True):
 u=setup();obj=0x1010000;u.reg_write(UC_X86_REG_EDI,obj)
 for off,v in [(0x814,0x1020000 if valid else 0),(0x808,2048),(0x824,0x1030000),(0x828,0x1040000)]:w(u,obj+off,v)
 end=0x4077bf if valid else 0x407a33
 u.emu_start(0x4077b9,end,count=30);assert u.reg_read(UC_X86_REG_EIP)==end
assert pe.get_data(0x3c8ae,6)==bytes.fromhex('39ae d8010000') or pe.get_data(0x3c8ae,2)==bytes.fromhex('39ae')
print('PASS speed selection, persistence, terminal state, render guards and skip removal')

# Follow the actual idle readiness comparison up to the action branch.
# Fix the near-threshold random roll so all three speeds see the same roll.
def frames_until_ready(speed, vehicle):
 u=setup(); unit=0x1020000; board=0x1010000
 w(u,unit+4,board);w(u,unit+0x10,2);w(u,unit+0x98,12)
 w(u,0x48d380,10);w(u,0x48ed68,speed)
 first,waiting,ready=(0x43efd8,0x43f035,0x43f010) if vehicle else (0x43e1ac,0x43e2eb,0x43e256)
 u.reg_write(UC_X86_REG_ESI,unit)
 def branch(u,pc,size,data):
  if pc in (waiting,ready):u.emu_stop()
  elif pc==0x45046d:u.reg_write(UC_X86_REG_EAX,1);ret(u)
 u.hook_add(UC_HOOK_CODE,branch)
 for frame in range(1,130):
  for step in range(speed):
   u.emu_start(first,0,count=200)
   pc=u.reg_read(UC_X86_REG_EIP)
   if pc==ready:return frame
   assert pc==waiting
 raise AssertionError("unit never ready")
for vehicle in (False, True):
 assert [frames_until_ready(s,vehicle) for s in (1,6,10)]==[121,21,13]
print("PASS native readiness threshold: 121 / 21 / 13 outer updates")
