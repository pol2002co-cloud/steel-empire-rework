from test_campaign import *

HEAD=0x1240000;NODE=HEAD+0x100;SECOND=NODE+0x100
def inventory(ident):
 u,allocated=manufacture_fixture(ident)
 assert call(u,'manufacture',[ARMY,int(C['table'],16)+(ident-17)*24])==1
 # Native crew removal, followed by the inventory state restored on save load.
 cdecl(u,0x416970,[NEW])
 assert r(u,NEW+0x8c)==r(u,NEW+0x90)==0
 w(u,ARMY+0x4c,0);w(u,ARMY+0x20,0);w(u,ARMY+0x24,0)
 w(u,TOWN+0x50a64,HEAD);w(u,TOWN+0x50a68,1)
 w(u,HEAD,NODE);w(u,HEAD+4,NODE);w(u,NODE,HEAD);w(u,NODE+4,HEAD);w(u,NODE+8,NEW)
 w(u,NEW+0x54,3210) # Keep this exact damaged instance, not a fresh factory copy.
 freed=[]
 def free_hook(u,a,n,d):
  if a==0x4500e6:
   freed.append(r(u,u.reg_read(UC_X86_REG_ESP)+4));ret(u)
 u.hook_add(UC_HOOK_CODE,free_hook)
 return u,allocated,freed

checks=0
for ident in range(17,22):
 u,allocated,freed=inventory(ident)
 money=bytes(u.mem_read(0x46e5d8,16));saved=bytes(u.mem_read(NEW,0x1a8))
 assert call(u,'stored',[TOWN,ident])==NODE
 assert call(u,'reassign',[ARMY,ident])==1
 assert allocated==[NEW] and freed==[NODE]
 assert r(u,ARMY+0x4c)==NEW and r(u,NEW+0x54)==3210 and r(u,NEW+0x8c)==COMMANDER
 assert r(u,TOWN+0x50a68)==0 and r(u,HEAD)==r(u,HEAD+4)==HEAD
 assert r(u,ARMY+0x20)==1 and r(u,ARMY+0x24)==int(r(u,NEW+8)==0)
 assert bytes(u.mem_read(0x46e5d8,16))==money
 assert call(u,'reassign',[ARMY,ident])==0 and freed==[NODE]
 # Complete native formation save/reload retains the assigned boss and HP.
 save=0x1200000;load=0x1210000;cdecl(u,0x419b70,[ARMY,save])
 def lookups(u,a,n,d):
  if a==0x436ee0:u.reg_write(UC_X86_REG_EAX,COMMANDER);ret(u,4)
  elif a==0x4162b0:u.reg_write(UC_X86_REG_EAX,0);ret(u,8)
 handle=u.hook_add(UC_HOOK_CODE,lookups);cdecl(u,0x419ca0,[save,load,TOWN]);u.hook_del(handle)
 machine=r(u,load+0x4c);assert machine and r(u,machine+4)==ident and r(u,machine+0x54)==3210
 checks+=1

# Every rejection happens before inventory unlink, crew binding, money or freeing.
for addr,value in [(ARMY,2),(ARMY+8,0),(ARMY+0x14,0),(ARMY+0x14,10),(ARMY+0x18,0),(ARMY+0x1c,2),(ARMY+0x20,1),(ARMY+0xfc,0),(ARMY+0x3c,NEW),(COMMANDER+0x38,9),(COMMANDER+4,1),(COMMANDER+0x54,0),(NEW+0x54,0),(NEW+0x8c,COMMANDER),(NEW+0x90,COMMANDER),(TOWN+4,2),(TOWN+0x50a68,0)]:
 u,allocated,freed=inventory(17);w(u,addr,value)
 regions=[(ARMY,0x300),(NEW,0x1a8),(HEAD,0x200),(COMMANDER,0x300),(0x46e5d8,16)]
 before=[bytes(u.mem_read(p,n)) for p,n in regions]
 assert call(u,'reassign',[ARMY,17])==0,(hex(addr),value)
 assert before==[bytes(u.mem_read(p,n)) for p,n in regions] and not freed
 checks+=1
u,allocated,freed=inventory(17)
for ident in [0,16,18,22,0xffffffff]:assert call(u,'reassign',[ARMY,ident])==0;checks+=1
for choice in [0,1]:
 u,allocated,freed=inventory(17);parent=0x1280000;fmtapi=0x13de000
 w(u,parent,0x462738);w(u,parent+0x50,TOWN);w(u,0x46019c,fmtapi)
 w(u,BASE+40,0) # Ownership permits re-equipping without replaying unlock events.
 for addr in [0x46e5d8,0x46e5dc,0x46e5e0]:w(u,addr,0)
 sequence=[0,choice,5];confirmations=[]
 def ui(u,a,n,d):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a==int(manifest['event_journal']['quest_art_select'],16):
   count=r(u,sp+12);assert r(u,sp+16)==(29 if count==2 else 24)
   label=r(u,r(u,sp+8));caption=bytes(u.mem_read(label,200)).split(b'\0')[0].decode('cp949')
   if count==2:confirmations.append(caption);assert '무료' in caption
   elif not confirmations:assert caption=='[보관] INF MK1'
   u.reg_write(UC_X86_REG_EAX,sequence.pop(0));ret(u,16)
  elif a==int(manifest['event_journal']['quest_art_speech'],16):
   assert r(u,sp+16)==29
   msg=bytes(u.mem_read(r(u,sp+12),240)).split(b'\0')[0].decode('cp949')
   if not confirmations and msg!='ui':assert '무료' in msg and '제작비' not in msg
   ret(u,16)
  elif a==fmtapi:u.mem_write(r(u,sp+4),b'ui\0');ret(u)
 u.hook_add(UC_HOOK_CODE,ui);call(u,'main',[parent])
 assert not sequence and len(confirmations)==1 and allocated==[NEW]
 assert r(u,TOWN+0x50a68)==choice and bool(freed)==(choice==0)
 assert all(r(u,addr)==0 for addr in [0x46e5d8,0x46e5dc,0x46e5e0])
 checks+=1
print('PASS boss inventory reassign:',checks,'cases; all five stored instances; native crew unbind/rebind and formation save/load; no charge, duplicate or premature unlink')
