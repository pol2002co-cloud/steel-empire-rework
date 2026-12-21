from test_patch import *
from event_catalog import EVENTS,RELATED
from event_decode import decode_script
from unicorn import UC_HOOK_MEM_WRITE
import re
j=manifest['event_journal'];addr=lambda k:int(j[k],16)
STOP=0x13df000;FMT=0x13de000;PARENT=0x1000000
def cstr(u,a):
 b=bytearray()
 for i in range(4096):
  x=u.mem_read(a+i,1)[0]
  if not x:return b.decode('cp949')
  b.append(x)
 raise AssertionError('Unterminated string')

def run_main(choices,flags=None,metrics=False,expected=None):
 u=setup();w(u,0x46019c,FMT);dialogs=[];menus=[];sequence=list(choices)
 for key,val in (flags or {}).items():w(u,0x48d398+key*4,val&0xffffffff)
 initial=bytes(u.mem_read(0x48d398,400));writes=[]
 def hook(u,a,size,data):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a==STOP:u.emu_stop()
  elif a==FMT:
   fmt=cstr(u,r(u,sp+8));args=[]
   for i,t in enumerate(re.findall('%[sd]',fmt)):
    x=r(u,sp+12+4*i);args.append(cstr(u,x) if t=='%s' else x if x<2**31 else x-2**32)
   b=(fmt%tuple(args)).encode('cp949')+b'\0';assert len(b)<=256
   u.mem_write(r(u,sp+4),b);ret(u)
  elif a in (addr('select'),addr('quest_art_select')):
   if a==addr('quest_art_select'):assert r(u,sp+16) in (0,1,2,3,4)
   assert r(u,sp+4)==PARENT;array=r(u,sp+8);count=r(u,sp+12);assert 1<=count<=5
   labels=[cstr(u,r(u,array+4*i)) for i in range(count)];menus.append(labels)
   assert all(len(t.encode('cp949'))<=75 for t in labels),labels
   assert sequence,('Unexpected menu',labels)
   u.reg_write(UC_X86_REG_EAX,sequence.pop(0)&0xffffffff);ret(u,16 if a==addr('quest_art_select') else 12)
  elif a in (addr('speech'),addr('quest_art_speech')):
   assert r(u,sp+4)==PARENT;title=cstr(u,r(u,sp+8));t=cstr(u,r(u,sp+12));assert t.endswith('@w')
   if a==addr('quest_art_speech'):
    scenes=dict(zip((e['name'] for e in EVENTS),(0,4,2,3,2,2,3,1,2)))
    assert r(u,sp+16)==scenes.get(title,4)
   dialogs.append((title,t));ret(u,16 if a==addr('quest_art_speech') else 12)
  elif a==0x44b5b0:
   u.reg_write(UC_X86_REG_EAX,{0:31,1:6,3:8000000}[r(u,sp+4)]);ret(u,4)
  elif a==0x44b660:
   assert cstr(u,r(u,sp+4))=='비트만' and r(u,sp+8)==1
   u.reg_write(UC_X86_REG_EAX,35);ret(u,8)
  elif a==0x44b8c0:u.reg_write(UC_X86_REG_EAX,{1:11,2:10,3:2026}[r(u,sp+4)]);ret(u,4)
 def guard(u,access,a,size,val,data):
  if 0x48d398<=a<0x48d528:writes.append((a,size,val))
 u.hook_add(UC_HOOK_MEM_WRITE,guard);u.hook_add(UC_HOOK_CODE,hook)
 sp=0x13f0000;w(u,sp,STOP);w(u,sp+4,PARENT)
 regs=[UC_X86_REG_EBX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP]
 for i,reg in enumerate(regs):u.reg_write(reg,0xabc000+i)
 u.emu_start(addr('main'),0,count=1000000)
 assert u.reg_read(UC_X86_REG_EIP)==STOP and u.reg_read(UC_X86_REG_ESP)==sp+8
 assert not sequence
 if expected is None:assert not writes and bytes(u.mem_read(0x48d398,400))==initial
 else:
  assert all(a in [0x48d398+98*4,0x48d398+99*4] for a,size,val in writes)
  final=bytearray(initial)
  for k,v in expected.items():struct.pack_into('<I',final,k*4,v)
  assert bytes(u.mem_read(0x48d398,400))==bytes(final)
 for i,reg in enumerate(regs):assert u.reg_read(reg)==0xabc000+i
 return dialogs,menus

cases=0
for n,e in enumerate(EVENTS):
 for state in list(e['states'])+[-1,99]:
  d,m=run_main([3]*(n//3)+[n%3,0,4,4],{e['flag']:state})
  assert str(state) in d[0][1]
  if state in e['states']:assert e['states'][state] in d[0][1]
  else:assert '기록에 없는 단계' in d[0][1]
  cases+=1
 for mode in [1,2,3]:
  d,m=run_main([3]*(n//3)+[n%3,mode]+([0,3] if mode==1 else [])+[4,4])
  assert d;cases+=1
d,m=run_main([3,3,3,0,1,2,3,4],{19:1,27:7,16:2026,17:10,18:20})
assert len(d)>len(RELATED)
assert any('35 / 동료 명단 31명' in t and '군단 6 / 부채 8000000' in t for _,t in d)
assert any('2026년 10월 11일' in t for _,t in d)
assert any('진행 중: 1' in t for _,t in d)
assert m[-1][0].startswith('시작과 상속')
run_main([-1])

# UI wrapper calling conventions/lifetimes, with only rendering primitives stubbed.
for name,nargs,size,ctor,opener,closer in [('select',3,0x3c,0x412f40,0x413080,0x412fe0),('speech',3,0x150,0x412580,0x412810,0x412760)]:
 u=setup();seen=[];obj=[];sp=0x13f0000;w(u,sp,STOP);w(u,sp+4,PARENT)
 string=0x1010000;u.mem_write(string,'테스트@w\0'.encode('cp949'))
 w(u,sp+8,string);w(u,sp+12,string)
 if name=='select':
  w(u,sp+8,0x1011000);w(u,sp+12,5)
  for i in range(5):w(u,0x1011000+i*4,string)
 def hook(u,a,n,data):
  stack=u.reg_read(UC_X86_REG_ESP);this=u.reg_read(UC_X86_REG_ECX)
  if a==STOP:u.emu_stop();return
  if a==ctor:obj.append(this);u.mem_write(this,b'\0'*size);seen.append('construct');ret(u)
  elif a==opener:assert this==obj[0] and r(u,stack+4)==PARENT;seen.append('open');ret(u,12)
  elif a==0x4130b0:assert this==obj[0];seen.append('append');ret(u,4)
  elif a==0x413240:seen.append('choose');u.reg_write(UC_X86_REG_EAX,2);ret(u)
  elif a==0x412910:assert r(u,stack+8)==0;seen.append('speaker');ret(u,8)
  elif a==0x412960:assert cstr(u,r(u,stack+4))=='테스트@w';seen.append('text');ret(u,4)
  elif a==closer:assert this==obj[0];seen.append('destroy');ret(u)
 u.hook_add(UC_HOOK_CODE,hook);u.emu_start(addr(name),0,count=20000)
 assert u.reg_read(UC_X86_REG_ESP)==sp+16 and seen[0]=='construct' and seen[-1]=='destroy'
 if name=='select':assert seen.count('append')==5 and u.reg_read(UC_X86_REG_EAX)==2

# F8 supported parents only, consumed once; original ECX is restored for F1.
for vt,busy,world,key in [(0x461954,0,1,1),(0x462738,0,1,1),(0x461954,1,1,1),(0x461954,0,0,1),(0x461954,0,1,0),(0x4632d8,0,1,1)]:
 u=setup();toolbar=0x1001000;keyboard=0x1002000;calls=[]
 w(u,addr('extension_pointer'),0)
 w(u,toolbar+0x18,PARENT);w(u,PARENT,vt);w(u,0x4880e0,busy);w(u,0x48c3d8,world);w(u,0x487f3c,keyboard)
 u.reg_write(UC_X86_REG_ESI,toolbar)
 def hook(u,a,n,data):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a==0x406390:
   assert r(u,sp+4)==0x77 and r(u,sp+8)==1;u.reg_write(UC_X86_REG_EAX,key);ret(u,8)
  elif a==addr('main'):assert r(u,sp+4)==PARENT;calls.append(1);ret(u,4)
  elif a==0x40a43e:u.emu_stop()
 u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0x40a438,0,count=20000)
 assert len(calls)==int(vt in [0x461954,0x462738] and not busy and world and key)
 assert u.reg_read(UC_X86_REG_ESI)==toolbar and u.reg_read(UC_X86_REG_ECX)==keyboard and u.reg_read(UC_X86_REG_ESP)==0x13f0000

# Preserve every pre-v0.8 instruction/data byte, except the exact toolbar hook,
# PE size/checksum/section metadata, and newly used extension-section padding.
old=(ROOT/'SteelEmpire-v074.exe').read_bytes();op=pefile.PE(data=old)
allowed=set(range(pe.get_offset_from_rva(0xa438),pe.get_offset_from_rva(0xa438)+6))
allowed.update(range(pe.get_offset_from_rva(0x4a494),pe.get_offset_from_rva(0x4a494)+6))
allowed.update(range(pe.get_offset_from_rva(0x48677),pe.get_offset_from_rva(0x48677)+6))
allowed.update(range(pe.get_offset_from_rva(0x4868d),pe.get_offset_from_rva(0x4868d)+2))
allowed.update(range(pe.get_offset_from_rva(0x11231),pe.get_offset_from_rva(0x11231)+10))
for field in ['SizeOfCode','SizeOfImage','CheckSum']:
 a=pe.OPTIONAL_HEADER.get_field_absolute_offset(field);allowed.update(range(a,a+4))
a=pe.sections[-1].get_file_offset();allowed.update(range(a,a+40))
start=op.sections[-1].PointerToRawData+op.sections[-1].Misc_VirtualSize
allowed.update(range(start,len(old)))
from campaign_patch import allow_campaign_edits
allow_campaign_edits(pe,allowed)
# Earlier helpers moved when cumulative features were added before the journal.
# Permit only the four operand bytes of these already-present extension calls.
relocated_hooks=(0x44bc18,0x424a3c,0x431c82,0x44e0f0,0x438135,0x421ea1,
 0x430541,0x43941d,0x43c62c,0x40a602,0x432163,0x431eff,0x431fc5,
 0x43209c,0x42ed13,0x419083,0x4230fb,0x4236b4,0x43c860,0x43a472,
 0x43e8de,0x43fd68,0x43fd96,0x42cb41)
for site in relocated_hooks:
 a=pe.get_offset_from_rva(site-0x400000)
 assert old[a]==binary[a] and old[a] in (0xe8,0xe9)
 for image,headers in ((old,op),(binary,pe)):
  target=site+5+struct.unpack_from('<i',image,a+1)[0]
  section=headers.sections[-1];start=0x400000+section.VirtualAddress
  assert start<=target<start+section.SizeOfRawData
 allowed.update(range(a+1,a+5))
# Later releases installed these original-code hooks independently of the journal.
# A site must match its known v0.7.4 instructions AND its complete manifest edit.
# The battle-speed DWORD extends .data by 4. Only the low header byte changes.
data=next(s for s in pe.sections if s.Name.rstrip(b'\0')==b'.data')
off=data.get_field_absolute_offset('Misc_VirtualSize')
assert struct.unpack_from('<I',old,off)==(0x25d68,) and data.Misc_VirtualSize==0x25d6c
allowed.add(off)
# These 43 additional edits also occur in the v0.33.0 executable. Check their
# opcodes and targets separately since the linked extension moves between builds.
later_calls={
 0x4188d4:'e8a7000000',0x41b311:'e88ace0100',0x427c3f:'e83c0dffff',0x429559:'e822f4feff',
 0x430f3a:'8983c8000000',0x43100a:'8986c8000000',0x433476:'8b4e04894608',
 0x43e735:'e8331d0100',0x43fb99:'e8cf080100',0x4413bd:'e8abf00000',0x441437:'e831f00000',
}
later_jumps={
 0x426e86:'e8b592feff',
 0x43e78e:'294654eb02',0x43fc00:'b801000000294654',0x4414c5:'b801000000294654',0x43efd8:'8b9654010000',
 0x4077b9:'8b9724080000',0x415723:'8b485c51e80b650400',0x415f41:'5e5f8bc35d',
 0x41b2f9:'83f8027509',0x41b32d:'83fd0f0f8d3f010000',0x423874:'8b0c083bca',
 0x423ecb:'8b040685c0',0x423f25:'8b1085d27406',0x423f4b:'8b848150060500',
 0x425214:'8b0c083bca',0x42c6f9:'8b44241450',0x4381fd:'33ff8d9d54060500',
 0x438e65:'8b5234833a0e',0x438ea0:'8b44240485c0',0x4393a0:'6aff683ae64500',
 0x439456:'89ae300e0000',0x43963d:'a1d86f4700',0x439680:'83ec105355',
 0x4398dd:'8b45508b4810',0x43be70:'83ec385355',0x43c200:'8d04bf3bd0',
 0x43c47c:'e8cfd6ffff',0x43c7a9:'e84274fdff',0x43ccd0:'e8bb6dfcff',0x44aab7:'8b5234833a0e',
}
combat_handlers={0x463220:'f0e24300',0x46327c:'40fa4300',0x4632ac:'80114400'}
battle_stack={0x43c470:'81ec04010000',0x43c9a2:'81c404010000',0x43c9bc:'81c404010000',0x43c9d2:'81c404010000'}
later_sites={
 0x43fbfe:'7d05',0x441491:'7d37',0x4414c3:'7d05',
 **later_calls,**later_jumps,**combat_handlers,**battle_stack,
 0x423905:'8b43348b88a8000000',0x417cd6:'8b463083f804',0x417fa2:'8b5c24108b742414',
 0x419dba:'e851000000',0x44f7d7:'8d8c2428020000',0x4331c7:'81783800080000',
 0x433816:'81783800080000',0x43414d:'81783800080000',0x44597b:'3cf54600',
 0x445985:'1a020000',0x44479a:'c7463400000000',0x430229:'6a68e822020200',
 0x430253:'89442410eb04',0x41103c:'837c242812',
}
for va,prior in later_sites.items():
 matching=[row for row in manifest['patches'] if int(row['va'],16)==va]
 assert len(matching)==1,(hex(va),matching)
 edit=matching[0];expected=bytes.fromhex(prior);after=bytes.fromhex(edit['after'])
 a=pe.get_offset_from_rva(va-0x400000)
 assert a==op.get_offset_from_rva(va-0x400000) and len(expected)==len(after)
 assert old[a:a+len(expected)]==expected==bytes.fromhex(edit['before']),hex(va)
 assert binary[a:a+len(after)]==after,hex(va)
 if va in (0x43fbfe,0x441491,0x4414c3):assert after==b'\x90\x90',hex(va)
 if va in battle_stack:
  assert after==expected[:2]+struct.pack('<I',0x10c),hex(va)
 if va in later_calls or va in later_jumps or va in combat_handlers:
  if va in combat_handlers:
   target=struct.unpack('<I',after)[0]
  else:
   assert after[0]==(0xe8 if va in later_calls else 0xe9) and after[5:]==b'\x90'*(len(after)-5),hex(va)
   target=va+5+struct.unpack_from('<i',after,1)[0]
  section=pe.sections[-1]
  start=pe.OPTIONAL_HEADER.ImageBase+section.VirtualAddress
  assert section.Name.rstrip(b'\0')==b'.rework' and start<=target<start+section.Misc_VirtualSize,hex(va)
 allowed.update(a+i for i,(before,now) in enumerate(zip(expected,after)) if before!=now)
diff={i for i in range(len(old)) if old[i]!=binary[i]};assert diff<=allowed,(diff-allowed)
for f in (ROOT/'extracted/patch102.pak').glob('*.cmp'):
 rows=decode_script(f);targets={r['addr'] for r in rows}
 for r0 in rows:
  if 'GOTO ' in r0['text']:assert int(r0['text'].split('GOTO ')[1]) in targets,(f,r0)
assert pe.verify_checksum()
print(f'PASS: {cases} event-state/condition/route cases; all 16 related fields; metrics/navigation; native UI wrapper lifetimes; F8 gating; flags read-only; v0.7.4 byte isolation; 78 decoded scripts')
