from test_patch import *
from campaign_patch import *
C=manifest['campaign'];STOP=0x13df000
WORLD=0x1000000;TOWN=0x1010000;CITY=0x1070000;ARMY=0x10d0000
OTHER=0x10e0000;COMMANDER=0x10f0000;MANAGER=0x1100000;RECORDS=0x1110000;NEW=0x1120000
def call(u,name,args=(),ecx=0):
 sp=0x13f0000;u.reg_write(UC_X86_REG_ESP,sp);w(u,sp,STOP)
 for i,v in enumerate(args):w(u,sp+4+i*4,v)
 u.reg_write(UC_X86_REG_ECX,ecx)
 u.emu_start(int(C.get(name,name),16),STOP,count=300000)
 assert u.reg_read(UC_X86_REG_ESP)==sp+4+4*len(args),(name,hex(u.reg_read(UC_X86_REG_ESP)))
 return u.reg_read(UC_X86_REG_EAX)
def cdecl(u,address,args):
 sp=0x13f0000;u.reg_write(UC_X86_REG_ESP,sp);w(u,sp,STOP)
 for i,v in enumerate(args):w(u,sp+4+i*4,v)
 u.emu_start(address,STOP,count=300000)
 assert u.reg_read(UC_X86_REG_ESP)==sp+4
 return u.reg_read(UC_X86_REG_EAX)
def fixture(hq=63):
 u=setup();w(u,0x48c3d8,WORLD);w(u,WORLD+0x23c,CITY);w(u,CITY+0x7c,TOWN)
 w(u,TOWN+4,hq);w(u,TOWN+8,12);return u

# Every mercenary faction is blocked by an occupied real city, independent of
# the city's original nationality, its garrison slot, or which map actor owns it.
cases=0
for idx,hq in enumerate(HEADQUARTERS):
 for occupied in [False,True]:
  for slot in [0,8,14]:
   u=fixture(hq);real=0x1130000;actor=0x1190000
   w(u,WORLD+0x240,actor);w(u,actor+0x7c,real);w(u,real+4,2)
   w(u,real+0x50654+slot*4,OTHER);w(u,OTHER,FACTIONS[idx]);w(u,OTHER+0x14,1)
   w(u,OTHER+0x1c,1 if occupied else 0)
   assert call(u,'eligible',[TOWN])==int(not occupied);cases+=1
for hq in [1,2,62,64,68,70,72,73,100]:
 assert call(fixture(hq),'eligible',[TOWN])==0

# Native ingress and final attachment agree on city ownership restrictions;
# reinforcements to an already occupied HQ remain possible.
for occupied,holding,expected in [(False,False,1),(True,False,0),(True,True,1)]:
 u=fixture();actor=0x11b0000;realactor=0x11c0000;real=0x1130000
 w(u,actor+0x808,ARMY);w(u,ARMY,1)
 w(u,WORLD+0x240,realactor);w(u,realactor+0x7c,real);w(u,real+4,2)
 if occupied:
  w(u,real+0x50654,OTHER);w(u,OTHER,12);w(u,OTHER+0x14,1);w(u,OTHER+0x1c,10)
 if holding:
  w(u,TOWN+0x50654,ARMY);w(u,ARMY+0x14,1);w(u,ARMY+0x1c,1)
 attached=[]
 def attach_hook(u,a,n,d):
  if a==0x421050:
   sp=u.reg_read(UC_X86_REG_ESP)
   assert [r(u,sp+4),r(u,sp+8)]==[actor,CITY]
   assert u.reg_read(UC_X86_REG_ECX)==WORLD
   attached.append(1);u.reg_write(UC_X86_REG_EAX,1);ret(u,8)
 u.hook_add(UC_HOOK_CODE,attach_hook)
 assert call(u,'attach',[actor,CITY],ecx=WORLD)==expected
 assert bool(attached)==bool(expected)
 assert r(u,OCCUPIED_ADDR)==expected

# Native replenishment is suspended only while a living player formation is
# stationed at a mercenary HQ. An empty HQ resumes the original AI.
for idx,hq in enumerate(HEADQUARTERS):
 for faction,count in [(1,1),(1,0),(FACTIONS[idx],1)]:
  u=fixture(hq);w(u,TOWN+0x50654,ARMY);w(u,ARMY,faction);w(u,ARMY+0x14,1);w(u,ARMY+0x1c,count)
  assert call(u,'garrison',[TOWN])==int(faction==1 and count>0)
  actor=0x11a0000;w(u,actor+0x7c,TOWN);sp=0x13f0000;w(u,sp,STOP);w(u,sp+4,actor)
  u.reg_write(UC_X86_REG_ESP,sp)
  hit=[]
  def ai_hook(u,a,n,d):
   if a==0x421805:hit.append(True);u.emu_stop()
  handle=u.hook_add(UC_HOOK_CODE,ai_hook)
  u.emu_start(0x421800,STOP,count=10000);u.hook_del(handle)
  assert bool(hit)!=(faction==1 and count>0)

# Income is paid once per month; withdrawal, enemy recapture and reload do not
# manufacture repeated payments. Init preserves existing event-force globals.
u=fixture();w(u,TOWN+0x50654,ARMY);w(u,ARMY,1);w(u,ARMY+0x14,1);w(u,ARMY+0x1c,1)
w(u,BASE+98*4,0x45564631);w(u,BASE+99*4,123);w(u,0x46e5d8,100)
for hour,money in [(720,150100),(720,150100),(721,150100),(1440,300100)]:
 w(u,0x48d388,hour);call(u,'revenue');assert r(u,0x46e5d8)==money
w(u,ARMY+0x14,0);w(u,0x48d388,2160);call(u,'revenue')
assert r(u,0x46e5d8)==300100 and r(u,OCCUPIED_ADDR)==0
assert r(u,BASE+98*4)==0x45564631 and r(u,BASE+99*4)==123
w(u,ARMY+0x14,1);w(u,0x48d388,2880);call(u,'revenue');assert r(u,0x46e5d8)==450100
# Original ledger settles on day 30; two calls in the same month pay only once.
for month,total in [(6,600100),(7,900100),(12,1050100),(13,1350100)]:
 hour=(month-1)*720+29*24
 w(u,0x48d388,hour);call(u,'revenue');call(u,'revenue')
 assert r(u,0x46e5d8)==total
w(u,0x46e5d8,1999900000);w(u,0x48d388,18*720+29*24);call(u,'revenue')
assert r(u,0x46e5d8)==2000000000


# A cleared debt displays its celebration once, then follows normal month-end
# wages/accounting on subsequent months instead of replaying the ending.
u=fixture()
for expected in [0x43030f,0x430348,0x430348]:
 u.reg_write(UC_X86_REG_ESP,0x13f0000)
 seen=[]
 def debt_hook(u,a,n,d):
  if a in [0x43030f,0x430348]:seen.append(a);u.emu_stop()
 h=u.hook_add(UC_HOOK_CODE,debt_hook);u.emu_start(0x430305,STOP,count=10000);u.hook_del(h)
 assert seen==[expected] and r(u,DEBT_ADDR)==1

# Refusing an event is not sufficient to unlock its boss.
for doctor in [0,1,5,6,7,8,10,11]:
 for rival in [0,7,10]:
  for kills in [(0,0),(1,0),(0,1),(1,1)]:
   u=fixture();w(u,BASE+40,doctor);w(u,BASE+20,rival)
   w(u,BASE+80,kills[0]);w(u,BASE+84,kills[1])
   for ident,expected in [(17,6<=doctor<=10),(18,doctor==10),(19,rival==10 and kills==(1,1))]:
    u.reg_write(UC_X86_REG_EAX,ident);assert call(u,'unlock')==int(expected);cases+=1
for flag,ident in [(9,20),(11,21)]:
 for state in [0,1,2,3,4,10,11]:
  u=fixture();w(u,BASE+flag*4,state);u.reg_write(UC_X86_REG_EAX,ident)
  assert call(u,'unlock')==int(state==10);cases+=1

def manufacture_fixture(ident):
 u=fixture(1);w(u,TOWN+8,1);w(u,TOWN+0x50654,ARMY)
 for off,val in [(0,1),(4,TOWN),(8,TOWN),(0x14,1),(0x18,2 if ident==19 else 1),(0x1c,1),(0x34,COMMANDER),(0xfc,COMMANDER)]:w(u,ARMY+off,val)
 for off,val in [(0,190),(8,3),(0x38,9 if ident==19 else 10),(0x54,100),(0x58,100),(0x48,50),(0x60,90),(0x64,50),(0x70,30)]:w(u,COMMANDER+off,val)
 w(u,0x4880f0,MANAGER);w(u,MANAGER,24);w(u,MANAGER+4,RECORDS)
 rec=RECORDS+(ident-1)*0x1a8
 for off,val in [(4,ident),(0x50,ident-7),(0x54,6000),(0x58,6000),(0x7c,3),(0x80,2),(0x84,1)]:w(u,rec+off,val)
 for flag in [5,9,10,11]:w(u,BASE+flag*4,10)
 for flag in [20,21]:w(u,BASE+flag*4,1)
 for addr in [0x46e5d8,0x46e5dc,0x46e5e0]:w(u,addr,10000000)
 allocations=[]
 def hook(u,a,n,d):
  if a==0x450452:
   sp=u.reg_read(UC_X86_REG_ESP);assert r(u,sp+4)==0x1a8
   allocations.append(NEW);u.reg_write(UC_X86_REG_EAX,NEW);ret(u)
 u.alloc_hook=u.hook_add(UC_HOOK_CODE,hook)
 return u,allocations

for i,boss in enumerate(BOSSES):
 ident,name,iron,oil,gold,condition=boss;u,allocations=manufacture_fixture(ident)
 row=int(C['table'],16)+i*24
 assert call(u,'manufacture',[ARMY,row])==1
 assert allocations==[NEW] and r(u,ARMY+0x4c)==NEW
 assert r(u,NEW)==1 and r(u,NEW+4)==ident and r(u,NEW+0x50)==ident-7
 assert r(u,NEW+0x8c)==COMMANDER and r(u,NEW+0x90)==0
 assert r(u,ARMY+0x20)==1 and r(u,ARMY+0x24)==1
 assert r(u,0x46e5d8)==10000000-gold and r(u,0x46e5dc)==10000000-iron and r(u,0x46e5e0)==10000000-oil
 # Execute the stock complete formation serializer and deserializer. Only the
 # master companion lookup and an empty equipment lookup are external fixtures.
 saved=0x1200000;loaded=0x1210000
 w(u,NEW+40,0x52574b03)
 cdecl(u,0x419b70,[ARMY,saved])
 assert r(u,saved+0x35a0+4*0xa0)==ident
 lookups=[]
 def load_hook(u,a,n,d):
  if a==0x436ee0:
   lookups.append(r(u,u.reg_read(UC_X86_REG_ESP)+4))
   u.reg_write(UC_X86_REG_EAX,COMMANDER);ret(u,4)
  elif a==0x4162b0:
   u.reg_write(UC_X86_REG_EAX,0);ret(u,8)
 handle=u.hook_add(UC_HOOK_CODE,load_hook)
 cdecl(u,0x419ca0,[saved,loaded,TOWN]);u.hook_del(handle)
 assert lookups==[190] and r(u,loaded+0x34)==COMMANDER
 assert r(u,NEW+40)==0x52574b03
 assert r(u,loaded+0x4c)==NEW and r(u,NEW+4)==ident
 assert r(u,NEW+0x8c)==COMMANDER and r(u,NEW+0x50)==ident-7
 assert r(u,NEW+0x88)==(12 if ident==21 else 0)
 allocations.clear()  # The allocator fixture reuses NEW for the load above.
 assert call(u,'manufacture',[ARMY,row])==0 and not allocations
 for off,value in [(0,12),(4,0),(8,0),(0x14,0),(0x18,0),(0x1c,2),(0x34,0),(0x3c,NEW)]:
  u,allocations=manufacture_fixture(ident);w(u,ARMY+off,value)
  assert call(u,'manufacture',[ARMY,row])==0 and not allocations
 for addr in [0x46e5d8,0x46e5dc,0x46e5e0]:
  u,allocations=manufacture_fixture(ident);w(u,addr,0)
  assert call(u,'manufacture',[ARMY,row])==2 and not allocations

# Execute the native battle-board factory for both player and enemy sides.
# Graphics constructors are boundary stubs; selection of the giant constructor,
# formation/crew inputs and commander assignment execute the unmodified engine.
for i,boss in enumerate(BOSSES):
 for side in [0,1]:
  u,_=manufacture_fixture(boss[0]);call(u,'manufacture',[ARMY,int(C['table'],16)+i*24])
  u.hook_del(u.alloc_hook);u.mem_map(0,0x1000)
  battle=0x1240000;otherarmy=0x1250000;otherchar=0x1260000
  w(u,otherarmy+0x34,otherchar);w(u,otherarmy+0xfc,otherchar)
  w(u,battle+0x4c,ARMY if side==0 else otherarmy)
  w(u,battle+0x50,otherarmy if side==0 else ARMY)
  calls=[];heap=[0x1270000]
  def factory_hook(u,a,n,d):
   sp=u.reg_read(UC_X86_REG_ESP)
   if a==0x450452:
    target=heap[0];heap[0]+=0x1000;u.reg_write(UC_X86_REG_EAX,target);ret(u)
   elif a in [0x4408e0,0x43f2a0,0x43d730]:
    calls.append((a,r(u,sp+8),r(u,sp+16),u.reg_read(UC_X86_REG_ECX)))
    ret(u,16);u.reg_write(UC_X86_REG_EAX,calls[-1][3])
  u.hook_add(UC_HOOK_CODE,factory_hook)
  call(u,'43a5a0',ecx=battle)
  giant=[c for c in calls if c[0]==0x4408e0]
  assert len(giant)==1 and giant[0][1:3]==(ARMY,NEW),giant
  assert r(u,battle+(0x200 if side==0 else 0x204))==giant[0][3]

# Full F9 menu dispatch, resource accounting, model artwork and both exits.
for ident,choices,locked,produced in [
 (17,[0,5],True,False),(17,[0,1,5],False,False),(17,[0,0,5],False,True),
 (18,[1,0,5],False,True),(19,[2,0,5],False,True),(20,[3,0,5],False,True),
 (21,[4,1,4,0,0,5],False,True),(21,[4,2],False,False),
]:
 u,allocations=manufacture_fixture(ident);parent=0x1280000
 api=0x13de000;w(u,0x46019c,api)
 w(u,parent,0x462738);w(u,parent+0x50,TOWN)
 if locked:w(u,BASE+40,0)
 sequence=list(choices);speeches=[];confirmations=[]
 boss=BOSSES[ident-17];art_id=29+ident-17
 def ui_string(ptr):return bytes(u.mem_read(ptr,255)).split(b'\0')[0].decode('cp949')
 def ui_hook(u,a,n,d):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a==int(manifest['event_journal']['quest_art_select'],16):
   count,scene=r(u,sp+12),r(u,sp+16)
   assert r(u,sp+4)==parent and scene==(art_id if count==2 else 24)
   labels=[ui_string(r(u,r(u,sp+8)+4*i)) for i in range(count)]
   if count==5:
    assert labels[0].startswith('[잠김]' if locked else '[해금]')
    assert [label.split('] ')[-1] for label in labels[:4]]==[row[1] for row in BOSSES[:4]]
   elif count==3:assert labels==['[해금] 포트레스','이전 목록','닫기']
   else:
    assert count==2 and labels==['자원 사용 후 제작 및 배치','취소']
    confirmations.append(labels)
   u.reg_write(UC_X86_REG_EAX,sequence.pop(0));ret(u,16)
  elif a==int(manifest['event_journal']['quest_art_speech'],16):
   assert r(u,sp+4)==parent and r(u,sp+16)==art_id
   speeches.append(ui_string(r(u,sp+12)));ret(u,16)
  elif a==api:
   dest=r(u,sp+4);fmt=ui_string(r(u,sp+8))
   output=(fmt%r(u,sp+12)).encode('cp949')+b'\0'
   assert len(output)<512
   u.mem_write(dest,output);u.reg_write(UC_X86_REG_EAX,len(output)-1);ret(u)
 u.hook_add(UC_HOOK_CODE,ui_hook);call(u,'main',[parent])
 assert not sequence and bool(allocations)==produced
 for addr,cost in zip([0x46e5dc,0x46e5e0,0x46e5d8],boss[2:5]):
  assert r(u,addr)==10000000-(cost if produced else 0)
 if choices==[4,2]:assert not speeches and not confirmations
 elif locked:assert boss[5] in speeches[0] and not confirmations
 else:
  assert boss[1] in speeches[0] and f'{boss[4]:,}' in speeches[0] and confirmations

# Hotkey input is limited to idle city screens; F8's separate hook is intact.
keys={0x75:int(manifest['world_events']['exports']['we_forum_command'],16),
      0x76:int(manifest['world_events']['exports']['we_city_services'],16),0x78:int(C['main'],16)}
for vt,busy,key in [(0x462738,0,k) for k in (*keys,0)]+[(0x462738,1,0x75),(0x461954,0,0x76),(0,0,0x78)]:
 u=fixture();toolbar=0x1280000;parent=0x1290000
 w(u,toolbar+0x18,parent);w(u,parent,vt);w(u,0x4880e0,busy);w(u,0x487f3c,0x1234)
 u.reg_write(UC_X86_REG_ESI,toolbar);opened=[]
 def key_hook(u,a,n,d):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a==0x406390:
   assert r(u,sp+4) in keys;u.reg_write(UC_X86_REG_EAX,int(key==r(u,sp+4)));ret(u,8)
  elif a in keys.values():opened.append(a);ret(u,4)
  elif a==int(manifest['world_events'].get('idle',manifest['world_events']['tick']),16):u.reg_write(UC_X86_REG_EAX,0);ret(u,4) # World scheduler has its own complete fixture.
  elif a==0x40a461:u.emu_stop()
 u.hook_add(UC_HOOK_CODE,key_hook);u.emu_start(0x40a45b,STOP,count=10000)
 assert opened==([keys[key]] if vt==0x462738 and not busy and key else [])
 assert u.reg_read(UC_X86_REG_ESI)==toolbar and u.reg_read(UC_X86_REG_ESP)==0x13f0000

# Ending overrides touch exactly one opcode each; all original dialogue,
# branch offsets and movies remain byte-for-byte intact.
scripts=patch_scripts(ROOT)
for name,pc in [('청산.cmp',199),('아시레마.cmp',10348)]:
 old=(ROOT/'extracted/patch102.pak'/name).read_bytes();new=scripts[name]
 assert len(old)==len(new) and struct.unpack_from('<I',new,pc*4)[0]==0x801e
 assert all(a==b or pc*4<=i<pc*4+4 for i,(a,b) in enumerate(zip(old,new)))
pak=(ROOT/'package/patch104.pak').read_bytes()
for name,flag,off,size,raw in entries(pak):
 if name in scripts:assert pak[off:off+size]==scripts[name]
assert pe.verify_checksum()
old=(ROOT/'SteelEmpire-v083.exe').read_bytes();op=pefile.PE(data=old);allowed=set()
allow_campaign_edits(pe,allowed)
for address,size in ((0x4381fd,8),(0x430253,6),(0x41103c,5),(0x430229,7),(0x44479a,7),(0x44597b,4),(0x445985,4),(0x4331c7,7),(0x433816,7),(0x43414d,7),(0x44f7d7,7),(0x417cd6,6),(0x417fa2,8),(0x419dba,5),(0x423905,9)):
 offset=pe.get_offset_from_rva(address-0x400000)
 allowed.update(range(offset,offset+size))
for field in ['CheckSum']:
 offset=pe.OPTIONAL_HEADER.get_field_absolute_offset(field);allowed.update(range(offset,offset+4))
offset=pe.sections[-1].get_file_offset();allowed.update(range(offset,offset+40))
allowed.update(range(op.sections[-1].PointerToRawData+op.sections[-1].Misc_VirtualSize,len(old)))
# XP pooling was extended in the appended section; later hook targets relocate.
allowed.update(range(pe.get_offset_from_rva(int(manifest['xp_share_prepare'],16)-0x400000),len(old)))
for edit in manifest['patches']:
 after=bytes.fromhex(edit['after'])
 if after[0] in (0xe8,0xe9):
  off=pe.get_offset_from_rva(int(edit['va'],16)-0x400000)
  allowed.update(range(off+1,off+5))
# The civilian Caranto visitor branch intentionally replaces these nine bytes.
visit_off=pe.get_offset_from_rva(0x1b32d)
assert old[visit_off:visit_off+9]==bytes.fromhex('83fd0f0f8d3f010000')
allowed.update(range(visit_off,visit_off+9))
# Additional engine edits since v0.8.3 must match their build records.
for edit in manifest["patches"]:
 off=pe.get_offset_from_rva(int(edit["va"],16)-0x400000)
 patch_bytes=bytes.fromhex(edit["after"])
 assert binary[off:off+len(patch_bytes)]==patch_bytes
 allowed.update(range(off,off+len(patch_bytes)))
for section in pe.sections:
 if section.get_file_offset()+8==0x270:
  assert section.Name.startswith(b".data") and section.VirtualAddress+section.Misc_VirtualSize<=pe.sections[3].VirtualAddress
  allowed.add(0x270)
assert {i for i in range(len(old)) if old[i]!=binary[i]}<=allowed
print(f'PASS campaign: {cases} eligibility/unlock cases; six HQ AI gates; once/month income and withdrawal; debt continuation; five native manufacture/save/load paths; 10 battle-board giant routes; F9 confirmation/cancel/locking/gating; same-PC ending scripts; v083 binary isolation')


for city, faction, kind, defenders, dest in [(40,1,3,0,0x41b475),(40,1,0,0,0x41b336),(39,1,3,0,0x41b336),(40,8,3,0,0x41b336),(39,1,0,15,0x41b475)]:
 u=setup();actor,target,army_,town_=0x1010000,0x1020000,0x1030000,0x1040000
 w(u,actor+0x808,army_);w(u,army_,faction);w(u,army_+0x18,kind);w(u,target+0x7c,town_);w(u,town_+4,city)
 u.reg_write(UC_X86_REG_EDI,actor);u.reg_write(UC_X86_REG_EBX,target);u.reg_write(UC_X86_REG_EBP,defenders)
 u.emu_start(0x41b32d,dest,count=25);assert u.reg_read(UC_X86_REG_EIP)==dest
print('PASS Caranto visitor decision: five cases')
