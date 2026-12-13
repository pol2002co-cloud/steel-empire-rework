"""Authored annual guardian formations; only ordinary native equipment records."""
import struct
from collections import Counter
from typing import NamedTuple

RUIN_NAMES=('카푸아유적','펠라유적','케브유적','고대유적')
CLASS_NAMES={2:'경보병',3:'중보병',4:'장갑척탄병',5:'해병',6:'장갑보병',7:'중장갑보병'}
MACHINE_NAMES={2:'그리폰MK5',4:'와이번MK2',5:'와이번MK4',12:'유니콘',13:'레드울프',14:'드레드노트',16:'키클롭스',22:'그런트',23:'나이트호크',24:'A.S.6'}
# Native4199fd/461384 reserves eighteen foot cells for the seven-tank formation.
ARMOR_SLOTS=(39,10,13,16,64,67,70)
AIR_SLOTS=(39,10,13,16,37,43,64,67,70)
MIXED_FOOT_SLOTS=(27,28,29,33,34,35,36,37,38,42,43,44,45,46,47,51,52,53)
INFANTRY_SLOTS=(39,)+tuple(i for i in range(81) if i not in (39,41))

_PATTERNS=(((6,38),(6,38),(3,46),(4,42)),
           ((5,44),(5,44),(6,38),(4,42)),
           ((4,42),(4,42),(6,38),(3,46)),
           ((6,38),(5,44),(4,42)))
_AIR=((5,5,5,5,5,2,2,22,22),
      (23,23,23,23,4,4,4,2,2),
      (5,2,2,2,2,5,5,24,24),
      (24,24,24,23,23,22,22,2,2))
_ARMOR=((13,13,13,13,14,14,16),
        (13,13,13,12,12,14,16),
        (13,13,13,16,16,14,14),
        (13,13,13,12,14,14,16))
_MIXED=(((7,40),)*12+((4,43),)*6,
        ((5,45),)*8+((7,40),)*6+((4,43),)*4,
        ((4,43),)*10+((7,40),)*8,
        ((5,45),)*6+((7,40),)*6+((6,46),)*6)

class Raid(NamedTuple):
 profile: int
 home: int
 title: str
 army_type: int
 machines: tuple
 foot: tuple

# Profiles 21..23 retain their original meaning for already pending encounters.
RAIDS=(
 Raid(21,63,'블랙파워 실험병기대',1,(18,),()),
 Raid(22,63,'블랙파워 공성대',1,(20,),()),
 Raid(23,0,'일식의 파수기',1,(16,13,13),_MIXED[0][:6]),
 Raid(24,66,'블랙크로우 기습대',1,(11,),((2,8),)*2),
 Raid(25,65,'화이트저스 기갑순찰대',1,(10,6,6),((2,10),)*2),
 Raid(26,67,'아이언메이스 중장갑대',1,(14,11,11),((3,25),)*4),
 Raid(27,71,'볼라이트닝 고속타격대',1,(13,7,7),((4,42),)*3),
 Raid(28,69,'레이크데빌 요격편대',2,(24,23,23,2,2),()),
 Raid(29,0,'붉은 거신',1,(13,11,11),((7,40),)*6),
 Raid(30,0,'창공의 심판자',2,(23,24,24,2,2,5,5),()),
 Raid(31,0,'황제의 유산',1,(16,13,13,14,14,13,13),_MIXED[0]),
 Raid(32,0,'황야의 늑대',1,(6,),((2,8),)*4),
 Raid(33,0,'붉은 송곳니',1,(10,6),((3,25),)*6),
 Raid(34,0,'강철 독수리',1,(11,10,10,6),((6,38),)*4),
 Raid(35,0,'푸른 사신',2,(23,2,2,4,4),()),
 Raid(36,0,'침묵의 기사단',1,(14,11,11),((7,40),)*12),
 Raid(37,0,'검은 장미',1,(13,13,7,7),((4,42),)*10),
 Raid(38,0,'동방의 망령',1,(13,14,14,13,13),((5,45),)*16),
 Raid(39,0,'멸망의 군세',1,(14,13,13,14,14,13,13),((4,42),)*18),
 Raid(40,0,'무사의 시험',0,(),((5,45),)*9+((6,38),)*10+((2,8),)*12),
)
RAID_MAX=RAIDS[-1].profile
assert [r.profile for r in RAIDS]==list(range(21,RAID_MAX+1))
RAID_MACHINE_NAMES={**MACHINE_NAMES,6:'고블린 MK2',7:'고블린 MK8',10:'고블린 MK4',11:'고블린 MK3',18:'INF MK2',20:'랜드배틀쉽'}
def raid_summary(raid):
 unit='기' if raid.army_type==2 else '대'
 names=RAID_MACHINE_NAMES if raid.home else {**RAID_MACHINE_NAMES,16:raid.title}
 parts=[f'{names[ident]} {n}{unit}' for ident,n in Counter(raid.machines).items()]
 parts.extend(f'{CLASS_NAMES[job]} {n}명' for job,n in Counter(job for job,_ in raid.foot).items())
 return ' / '.join(parts)

def _summary(g):
 pieces=[]
 for ident,count in Counter(g['machines']).items():pieces.append(MACHINE_NAMES[ident]+' '+str(count)+'대')
 for job,count in Counter(job for job,weapon in g['foot']).items():pieces.append(CLASS_NAMES[job]+' '+str(count)+'명')
 return 'Lv'+str(g['level'])+' / '+' · '.join(pieces)+' / 보스형 제외'

GUARDIANS=[]
for ruin in range(4):
 for stage in range(1,4):
  foot=((7,38),)+tuple(_PATTERNS[ruin][i%len(_PATTERNS[ruin])] for i in range(79)) if stage==1 else _MIXED[ruin] if stage==3 else ()
  machines=_AIR[ruin] if stage==2 else _ARMOR[ruin] if stage==3 else ()
  g=dict(profile=6+ruin*3+stage-1,ruin=ruin,stage=stage,level=20+stage*10,
         army_type=(0,2,1)[stage-1],name=RUIN_NAMES[ruin]+' '+str(stage)+'단계 수호대',foot=foot,machines=machines)
  g['summary']=_summary(g);GUARDIANS.append(g)
GUARDIANS=tuple(GUARDIANS)

def _validate():
 assert len(GUARDIANS)==12 and len(INFANTRY_SLOTS)==80
 assert len(set(INFANTRY_SLOTS))==80 and len(set(MIXED_FOOT_SLOTS))==18
 assert set(ARMOR_SLOTS).isdisjoint(MIXED_FOOT_SLOTS)
 for g in GUARDIANS:
  assert g['profile']==6+g['ruin']*3+g['stage']-1
  assert g['level']=={1:30,2:40,3:50}[g['stage']]
  assert len(g['foot'])=={1:80,2:0,3:18}[g['stage']]
  assert len(g['machines'])=={1:0,2:9,3:7}[g['stage']]
  assert all(ident in MACHINE_NAMES and not 17<=ident<=21 for ident in g['machines'])
  allowed={38:{6,7},40:{6,7},42:{4},43:{4},44:{5},45:{5},46:{1,2,3,4,5,6,7}}
  assert all(job in allowed.get(weapon,set()) for job,weapon in g['foot'])
_validate()

def generate_header():
 def quoted(text):return '"'+''.join('\\%03o'%b for b in text.encode('cp949'))+'"'
 rows=[]
 for g in GUARDIANS:
  rows.append('{'+','.join([quoted(g['name']),quoted(g['summary'])]+[str(g[k])+'u' for k in ('profile','level')]+[str(len(g[k]))+'u' for k in ('foot','machines')])+'}')
 guardians='static const EXGuardian EX_GUARDIANS[12]={\n'+',\n'.join(rows)+'\n};\n'
 raids=',\n'.join('{%d,%d,%s,%s}'%(r.home,r.profile,quoted(r.title),quoted(raid_summary(r))) for r in RAIDS)
 return guardians+'static const EXRaid EX_RAIDS[]={\n'+raids+'\n};\n'


def emit(put,code,person,destroy,temp_magic):
 records=[]
 invasion=tuple(dict(GUARDIANS[i],level=level) for i,level in ((0,75),(10,80),(11,85)))
 raid=tuple(dict(stage=1 if not r.army_type else 2 if r.army_type==2 else 3,level=1,army_type=r.army_type,
                 machines=r.machines,foot=r.foot,side=r.home-51 if r.home else 12) for r in RAIDS)
 for g in (*GUARDIANS,*invasion,*raid):
  slots=INFANTRY_SLOTS if g['stage']==1 else MIXED_FOOT_SLOTS
  foot=put(b''.join(struct.pack('<3I',slot,job,weapon) for slot,(job,weapon) in zip(slots,g['foot']))) if g['foot'] else 0
  slots=AIR_SLOTS if g['stage']==2 else ARMOR_SLOTS
  vehicles=put(b''.join(struct.pack('<3I',slot,(slot//27)*3+(slot%9)//3,ident) for slot,ident in zip(slots,g['machines']))) if g['machines'] else 0
  records.extend((g['level'],g['army_type'],len(g['machines']),vehicles,len(g['foot']),foot,g.get('side',12)))
 eclipse_data=put(struct.pack('<32s14I','일식의 파수기'.encode('cp949'),9200,9200,410,440,550,500,210,7,4,1,110,48,60,36))
 bosses=put(b''.join(struct.pack('<32s14I',r.title.encode('cp949'),hp,hp,p,p,p,p,d,7,4,1,110,48,60,36)
                    for r,hp,p,d in zip(RAIDS[8:11],(7500,8500,18000),(320,400,600),(185,160,255))))
 table=put(struct.pack('<%dI'%len(records),*records))
 helper=code(f'''
   push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,16;
   mov eax,[ebp+12]; sub eax,6; cmp eax,{len(records)//7-1}; ja invalid;
   imul eax,eax,28; add eax,{table}; mov [ebp-16],eax;
 mov edx,[eax];cmp dword ptr [ebp+12],21;jb level_fixed;mov edx,[ebp+16];
 level_fixed:mov [ebp-28],edx;
   push 0x55b0; call 0x450452; add esp,4;
   test eax,eax; jz invalid;
   mov esi,eax; mov edi,eax; xor eax,eax; mov ecx,0x156c; cld; rep stosd;
   mov eax,[ebp-16]; mov eax,[eax+24]; mov [esi],eax; mov eax,[ebp+8]; mov [esi+4],eax;
   mov dword ptr [esi+0x14],15; mov dword ptr [esi+0x55ac],{temp_magic};
   mov eax,[ebp-16]; mov eax,[eax+4]; mov [esi+0x18],eax;
   xor ebx,ebx;
 vehicles:
   mov eax,[ebp-16]; cmp ebx,[eax+8]; jae foot_begin;
   mov edi,ebx; imul edi,edi,12; add edi,[eax+12];
   mov ecx,10; cmp dword ptr [eax+4],2; jne crew; mov ecx,9;
 crew:
   push 0; push dword ptr [ebp-28]; push ecx; push dword ptr [edi]; push esi; call {person};
   test eax,eax; jz failed; mov [ebp-20],eax;
   push dword ptr [edi+8]; mov ecx,[0x4880f0]; call 0x416660;
   test eax,eax; jz failed;
   mov [ebp-24],eax;
 test ebx,ebx;jnz ordinary;
 cmp dword ptr [ebp+12],23;je eclipse;
 cmp dword ptr [ebp+12],29;jb ordinary;
 cmp dword ptr [ebp+12],31;ja ordinary;
 push esi;push edi;mov esi,[ebp+12];sub esi,29;imul esi,esi,88;add esi,{bosses};jmp copy_boss;
 eclipse:
 push esi;push edi;mov esi,{eclipse_data};copy_boss: lea edi,[eax+12];mov ecx,8;rep movsd dword ptr es:[edi], dword ptr [esi];
 lea edi,[eax+0x54];mov ecx,14;rep movsd dword ptr es:[edi], dword ptr [esi];pop edi;pop esi;
 ordinary: mov edx,[edi+4]; mov [esi+edx*4+0x3c],eax;
   mov dword ptr [eax],15; inc dword ptr [esi+0x20];
   cmp dword ptr [eax+8],0; jne bind; inc dword ptr [esi+0x24];
 bind:
   push 0; push dword ptr [ebp-20]; push eax; call 0x4168b0; add esp,12;
   mov eax,[ebp-24]; mov edx,[ebp-20]; cmp [eax+0x8c],edx; jne failed;
   inc ebx; jmp vehicles;
 foot_begin:
   xor ebx,ebx;
 foot:
   mov eax,[ebp-16]; cmp ebx,[eax+16]; jae ready;
   mov edi,ebx; imul edi,edi,12; add edi,[eax+20];
   push dword ptr [edi+8]; push dword ptr [ebp-28]; push dword ptr [edi+4]; push dword ptr [edi]; push esi; call {person};
   test eax,eax; jz failed; inc ebx; jmp foot;
 ready:
   mov eax,esi; jmp done;
 failed:
   push esi; call {destroy};
 invalid:
   xor eax,eax;
 done:
   add esp,16; pop edi; pop esi; pop ebx; pop ebp; ret 12;
 ''')
 return helper

if __name__=='__main__':
 _validate();header=generate_header();header.encode('ascii');assert header.count('u,')>12
 print('PASS guardian catalogue:12 authored profiles, fixed30/40/50, legal weapon classes, ordinary equipment and bounded formations')
