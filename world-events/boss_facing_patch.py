"""Player-only reverse-view art with native animation/event metadata.

Clone metadata from the user's owned resources at runtime, never ship copied
animation tables. Each frame owns its clone through the native +54 destructor.
Only sprite indices, draw offsets and muzzle offsets change. Original durations,
frame events, combat stats, part destruction and enemy resources remain native.
"""
import struct,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
TAG=0x52574253
FETCH_SITES={0x440c98:'body',0x440cbd:'body',0x440ce2:'body',0x43ec7e:'part',0x43ec9c:'part'}
BIND_SITES=(0x440ca4,0x440cc9,0x440cee,0x43ec8a,0x43eca8)
SITES={**{a:5 for a in FETCH_SITES},**{a:5 for a in BIND_SITES},0x440c80:6}

def allow_facing_edits(pe,allowed):
 # Helper growth relocates later code and tables inside our appended section.
 # Original sections still require an individually listed native patch site.
 section=pe.sections[-1]
 allowed.update(range(section.PointerToRawData,section.PointerToRawData+section.SizeOfRawData))
 for typ in pe.DIRECTORY_ENTRY_RESOURCE.entries:
  if str(typ.name)=='SPRITE':
   for e in typ.directory.entries:
    if e.id in (132,168,169):
     meta=e.directory.entries[0].data.struct
     lo=pe.get_offset_from_rva(meta.OffsetToData);allowed.update(range(lo,lo+meta.Size))
 from tavern_upgrade_patch import PATCH_SITES as tavern_sites
 from tavern_safety import SITES as inn_sites
 tavern_sites={**tavern_sites,**inn_sites}
 from civic_upgrade_patch import PATCH_SITES as civic_sites
 from feedback_combat_patch import PATCH_SITES as feedback_sites
 from exeros_transport_patch import PATCH_SITES as exeros_sites
 from world_event_actions import PATCH_SITES as world_event_sites
 from world_event_dispatch import PATCH_SITES as dispatch_bytes
 from retraining_notice_patch import PATCH_SITES as retraining_bytes
 from ruin_visits import PATCH_SITES as ruin_bytes
 dispatch_bytes={**dispatch_bytes,**retraining_bytes,**ruin_bytes}
 dispatch_sites={va:len(raw) for va,raw in dispatch_bytes.items()}
 from march_hooks import SITES as march_sites
 from samurai_native import SITES as samurai_sites
 from edition import SITES as edition_sites
 from priority import SITES as priority_sites
 from dialog_withdrawal import SITES as dialog_sites
 table_sites={0x436db0:6,0x435e92:6,0x44b10f:6,0x438624:9,**march_sites,**samurai_sites,**edition_sites,**priority_sites,**dialog_sites,0x43e3c5:9,0x43e3dd:6,0x4151fa:5,0x41bdd0:7,0x40b4fa:7,0x40bade:7,0x40be55:7,0x43a6e7:5,0x43a874:5,0x43da90:5,0x43deec:5,0x415211:7,0x415218:7,0x4152dc:7,0x4152e3:7,0x4152ed:5,0x42ef09:5,0x41bdb7:5,0x42db56:5,0x41c2c9:5}
 for va,n in {**tavern_sites,**civic_sites,**feedback_sites,**exeros_sites,**world_event_sites,**dispatch_sites,**table_sites}.items():
  off=pe.get_offset_from_rva(va-0x400000);allowed.update(range(off,off+n))
 assert pe.sections[-1].SizeOfRawData==0x105000
 assert pe.OPTIONAL_HEADER.SizeOfImage==pe.sections[-1].VirtualAddress+0x105000
 for field in ['SizeOfCode','SizeOfImage']:
  off=pe.OPTIONAL_HEADER.get_field_absolute_offset(field);allowed.update(range(off,off+4))
 for va,n in SITES.items():
  off=pe.get_offset_from_rva(va-0x400000);allowed.update(range(off,off+n))

def emit(put,asm,address,patch):
 def code(t):return put(asm(t,address()))
 config=json.loads((ROOT/'boss-facing-v098/art-manifest.json').read_text(encoding='utf-8'))
 descriptors=[]
 for boss in config['bosses']:
  parts=[]
  for art in [boss['body'],*boss['parts']]:
   sprite=put((ROOT/'boss-facing-v098'/art['rle']).read_bytes())
   parts.append(put(struct.pack('<5i',sprite,*art['offset'],*art['muzzle'])))
  descriptors.append(put(struct.pack('<14I',*(parts+[0]*(14-len(parts))))))
 table=put(struct.pack('<5I',*descriptors))
 # stdcall clone(original NR2, art descriptor). No shared resource mutation.
 clone=code(f'''
   push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,8;
   mov esi,[ebp+8]; mov ebx,[ebp+12]; test esi,esi; jz original;
   test ebx,ebx; jz original; mov eax,[esi+4]; cmp eax,1; jb original;
   cmp eax,1024; ja original; imul eax,eax,144; add eax,0x40;
   mov [esp],eax; push eax; call 0x450452; add esp,4;
   test eax,eax; jz original; mov [esp+4],eax; mov edi,eax;
   mov ecx,[esp]; sub ecx,12; rep movsb;
   mov edi,[esp+4]; mov dword ptr [edi],{TAG};
   mov ecx,[edi+4]; lea edx,[edi+0x34];
 frame: mov dword ptr [edx],0;
   mov eax,[ebx+4]; mov [edx+12],eax;
   mov eax,[ebx+8]; mov [edx+16],eax;
   cmp dword ptr [edx+20],0; je nofire;
   cmp dword ptr [edx+24],0; je nofire;
   cmp dword ptr [edx+20],0xcdcdcdcd; je nofire;
   cmp dword ptr [edx+24],0xcdcdcdcd; je nofire;
   mov eax,[ebx+12]; mov [edx+20],eax;
   mov eax,[ebx+16]; mov [edx+24],eax;
 nofire:
   add edx,144; dec ecx; jnz frame;
   mov dword ptr [edx],0x454c525f; mov dword ptr [edx+4],1;
   add edx,8; mov eax,[ebx]; sub eax,edx; mov [edx],eax;
   mov eax,edi; jmp done;
 original: mov eax,[ebp+8];
 done: add esp,8; pop edi; pop esi; pop ebx; pop ebp; ret 8
 ''')
 # Bind owns only newly cloned buffers. Reinitializing a unit releases its
 # previous clone before replacing it, and stock frame cleanup releases the last.
 bind=code(f'''
   push ebp; mov ebp,esp; push ebx; push esi;
   mov esi,ecx; mov ebx,[ebp+8]; mov eax,[esi+0x54]; test eax,eax; jz bind;
   push eax; call 0x4500e6; add esp,4; mov dword ptr [esi+0x54],0;
 bind: push ebx; mov ecx,esi; call 0x413e90;
   cmp dword ptr [ebx],{TAG}; jne done; mov [esi+0x54],ebx;
 done: mov eax,1; pop esi; pop ebx; pop ebp; ret 4
 ''')
 body=code(f'''
   push ebp; mov ebp,esp; push ebx; push esi; push edi;
   mov edi,esi; push dword ptr [ebp+12]; push dword ptr [ebp+8]; call 0x446490;
   cmp dword ptr [edi+0x34],0; jne done;
   mov edx,[edi+0x28]; sub edx,10; cmp edx,4; ja done;
   mov edx,[edx*4+{table}]; push dword ptr [edx]; push eax; call {clone};
 done: pop edi; pop esi; pop ebx; pop ebp; ret 8
 ''')
 from legend_combat_art import emit as emit_legend_art
 legend_selector,legend_art=emit_legend_art(put,asm,address)
 part=code(f'''
   push ebp; mov ebp,esp; push ebx; push esi; push edi;
   mov edi,ebx; mov esi,ecx;
   mov edx,[edi+0x160]; test edx,edx; jz stock;
   cmp dword ptr [edx],0x463268; jne stock;
   push dword ptr [ebp+8]; call {legend_selector}; test eax,eax; jnz done;
 stock:
   mov ecx,esi; push dword ptr [ebp+12]; push dword ptr [ebp+8]; call 0x446490;
   mov edx,[edi+0x160]; test edx,edx; jz done;
   cmp dword ptr [edx],0x463298; jne done;
   cmp dword ptr [edx+0x34],0; jne done;
   mov edx,[edx+0x28]; sub edx,10; cmp edx,4; ja done;
   mov edx,[edx*4+{table}]; mov ecx,[ebp+8]; movzx ecx,byte ptr [ecx+3];
   or ecx,32; sub ecx,97; cmp ecx,12; ja done; inc ecx;
   push dword ptr [edx+ecx*4]; push eax; call {clone};
 done: pop edi; pop esi; pop ebx; pop ebp; ret 8
 ''')
 # Native stat refresh rebuilds part objects. Release owned player part
 # resources before replacement so repeated refreshes do not retain clones.
 refresh=code('''
   pushfd; pushad; mov esi,ecx;
   cmp dword ptr [esi+0x34],0; jne done;
   mov ebx,[esi+0x148]; cmp ebx,13; ja done; xor edi,edi;
 loop: cmp edi,ebx; jae done;
   mov ecx,[esi+edi*4+0xf8]; test ecx,ecx; jz next;
   cmp dword ptr [ecx],0x463250; jne next;
   cmp [ecx+0x160],esi; jne next;
   mov dword ptr [esi+edi*4+0xf8],0; mov eax,[ecx]; push 1; call dword ptr [eax];
 next: inc edi; jmp loop;
 done: popad; popfd; push esi; mov esi,ecx; push edi; push 1; jmp 0x440c86
 ''')
 patch(0x440c80,bytes.fromhex('568bf1576a01'),asm(f'jmp {refresh}',0x440c80)+b'\x90')
 for va,kind in FETCH_SITES.items():
  patch(va,asm('call 0x446490',va),asm(f'call {body if kind=="body" else part}',va))
 for va in BIND_SITES:
  patch(va,asm('call 0x413e90',va),asm(f'call {bind}',va))
 return dict(legend_combat_art=legend_art,boss_facing=dict(table=hex(table),clone=hex(clone),bind=hex(bind),body_fetch=hex(body),part_fetch=hex(part),refresh=hex(refresh),
   tag=hex(TAG),art=config,rule='Five player giants use northwest-facing separated body/weapon sprites. Native animation metadata is cloned at runtime, preserving timing and events; each weapon has matching alpha hit and muzzle coordinates. Enemy resources untouched.'))
