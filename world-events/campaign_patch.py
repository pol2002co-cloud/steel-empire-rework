"""Post-story campaign and event-gated boss construction.

Reserved script globals 94..97 remain inside the stock serialized 100 DWORDs.
No personal save is edited. Machine type and giant-unit constructors are stock.
"""
import struct

BASE=0x48d398
MAGIC_ADDR=BASE+94*4
DEBT_ADDR=BASE+95*4
OCCUPIED_ADDR=BASE+96*4
MONTH_ADDR=BASE+97*4
MAGIC=0x43504e31
FACTIONS=(12,14,15,16,18,20)
HEADQUARTERS=(63,65,66,67,69,71)
BOSSES=(
    (17,'INF MK1',400,150,1500000,'깽디쉬박사: INF-MK1 격파 이후'),
    (18,'INF MK2',600,200,2000000,'깽디쉬박사 사건 완료'),
    (19,'블랙드래곤',500,400,2500000,'라이벌: 잽, 스톤해머와 최종 상대 격파'),
    (20,'랜드배틀쉽',1000,300,3000000,'고대인의유적: 신의 눈 전달 완료'),
    (21,'포트레스',1500,600,5000000,'최후의결전: 최종 승리'),
)
PATCH_SITES={0x41b2b9:5,0x41ae08:5,0x41b47a:5,0x41b386:5,0x430053:5,
             0x421800:5,0x43016b:5,0x430197:8,0x430209:6,0x430305:10,0x43031e:5,0x40a45b:6,0x443d26:5}


def allow_campaign_edits(pe,allowed):
    from quest_convenience_patch import PATCH_SITES as quest_sites
    from seasonal_rewards_patch import REWARD_SITES
    seasonal_sites={site:6 for site in REWARD_SITES}
    seasonal_sites[0x43a506]=8
    from deputy_support_patch import DEPUTY_SITES
    support_sites={site:9 for site,_,_ in DEPUTY_SITES}
    support_sites.update({0x430203:6,0x43d920:6,0x42f220:7})
    for va,size in {**quest_sites,**seasonal_sites,**support_sites}.items():
        offset=pe.get_offset_from_rva(va-0x400000)
        allowed.update(range(offset,offset+size))
    for va,size in PATCH_SITES.items():
        offset=pe.get_offset_from_rva(va-0x400000)
        allowed.update(range(offset,offset+size))
    from boss_layout_patch import allow_boss_layout_edits
    allow_boss_layout_edits(pe,allowed)


def patch_scripts(root):
    """Same-width opcode edits preserve every pre-existing trigger PC."""
    from event_decode import decode_script
    changes={}
    for name,pc in [('청산',199),('아시레마',10348)]:
        path=root/'extracted/patch102.pak'/(name+'.cmp')
        rows=decode_script(path)
        row=next(r for r in rows if r['addr']==pc)
        assert row['text']=='ExitFrame()' and row['end']==pc+1
        data=bytearray(path.read_bytes())
        assert struct.unpack_from('<I',data,pc*4)[0]==0x8022
        struct.pack_into('<I',data,pc*4,0x801e)  # WorldFrame(), also zero arguments
        changes[name+'.cmp']=bytes(data)
    # Change only complete NUL-terminated item arguments in the shipped town scripts.
    # The equal byte width preserves opcode positions in existing campaigns.
    folder=root/'extracted/patch102.pak'
    for path in sorted(folder.glob('*.cmp')):
        data=changes.get(path.name,path.read_bytes())
        fixed=data
        for caliber in (30,35,55,65,75):
            wrong=(f'{caliber}mm 바추카'+chr(0)).encode('cp949')
            right=(f'{caliber}mm 바주카'+chr(0)).encode('cp949')
            fixed=fixed.replace(wrong,right)
        if fixed!=data:changes[path.name]=fixed
    # Native temporary player formations must not use expedition slots 10..13.
    # Keep enemy formation 10 unchanged, including reversed Caranto ordering.
    for city,pcs in [('베브',(778,800,835)),('사키로',(1534,1558,1595)),('카란토',(1608,1620,1657))]:
     path=folder/(city+'.cmp')
     rows={r['addr']:r for r in decode_script(path)}
     data=bytearray(changes.get(path.name,path.read_bytes()))
     for pc,op in zip(pcs,('SallyTroop','Battle','DestroyTroop')):
      row=rows[pc]
      assert row['text'].startswith(op+'(') and "'', 10" in row['text']
      pos=pc+(10 if city=='카란토' and op=='Battle' else 4)
      assert pos<row['end'] and struct.unpack_from('<4I',data,(pos-3)*4)==(5,0,1,10)
      struct.pack_into('<I',data,pos*4,14)
     changes[path.name]=bytes(data)
    return changes


def emit(put,asm,address,patch,journal,convenience=None,imperial=None,black_power=None,world_events=None):
    def code(t):return put(asm(t,address()))
    def s(t):return put(t.encode('cp949')+b'\0')
    def arr(v):return put(struct.pack('<%dI'%len(v),*v))
    select=int(journal['event_journal']['quest_art_select'],16)
    speech=int(journal['event_journal']['quest_art_speech'],16)
    liberation=int(convenience['quest_convenience']['liberation'],16) if convenience else 0x448410
    process=int(convenience['quest_convenience']['process'],16) if convenience else 0
    imperial_eligible=int(imperial['imperial_campaign']['eligible'],16) if imperial else 0
    imperial_seed=int(imperial['imperial_campaign']['seed'],16) if imperial else 0
    black_power_restore=int(black_power['black_power_return']['restore'],16) if black_power else 0
    world_tick=int(world_events['world_events'].get('idle',world_events['world_events']['tick']),16) if world_events else 0
    init=code(f'''
      cmp dword ptr [{MAGIC_ADDR}],{MAGIC}; je done;
      mov dword ptr [{DEBT_ADDR}],0; mov dword ptr [{OCCUPIED_ADDR}],0;
      mov dword ptr [{MONTH_ADDR}],0; mov dword ptr [{MAGIC_ADDR}],{MAGIC};
    done: ret
    ''')
    # ExitFrame can resume a queued city without a camera or sprite layer.
    # Pop it through the usual release path before fade-in draws the map.
    resume=code('''
      mov eax,[ecx]; cmp eax,0x462738; jne draw;
      cmp dword ptr [ecx+0x38],0; je discard;
      cmp dword ptr [ecx+0x34],0; je discard;
    draw: call dword ptr [eax+0x18]; jmp 0x443d2b;
    discard: mov dword ptr [esi+4],5; mov dword ptr [esi+8],8; jmp 0x443d90
    ''')
    patch(0x443d26,bytes.fromhex('8b01ff5018'),asm(f'jmp {resume}',0x443d26))
    # EAX=HQ town record -> bit index, -1 for every other town.
    index_code=['mov edx,[eax+4]']
    for i,ident in enumerate(HEADQUARTERS):
        index_code += [f'cmp edx,{ident}',f'je found{i}']
    index_code+=['mov eax,-1','ret']
    for i in range(6):index_code += [f'found{i}: mov eax,{i}','ret']
    index=code(';'.join(index_code))
    factions=arr(FACTIONS)
    # stdcall eligible(town record). Towns 1..62 are actual cities; the six
    # mercenary headquarters do not themselves count as occupied cities.
    eligible=code(f'''
      push ebp; mov ebp,esp; push ebx; push esi; push edi;
      mov eax,[ebp+8]; test eax,eax; jz no; call {index};
      cmp eax,6; jae no; mov ebx,[eax*4+{factions}];
      mov esi,[0x48c3d8]; test esi,esi; jz no; add esi,0x23c;
      mov edi,100;
    town: mov eax,[esi]; test eax,eax; jz nexttown;
      mov edx,[eax+0x7c]; test edx,edx; jz nexttown;
      cmp dword ptr [edx+4],62; ja nexttown;
      push esi; push edi; lea esi,[edx+0x50654]; mov edi,15;
    troop: mov eax,[esi]; test eax,eax; jz nexttroop;
      cmp [eax],ebx; jne nexttroop;
      cmp dword ptr [eax+0x14],0; je nexttroop;
      cmp dword ptr [eax+0x1c],0; jg blocked;
    nexttroop: add esi,4; dec edi; jnz troop;
      pop edi; pop esi;
    nexttown: add esi,4; dec edi; jnz town;
      mov eax,1; jmp done;
    blocked: pop edi; pop esi;
    no: xor eax,eax;
    done: pop edi; pop esi; pop ebx; pop ebp; ret 4
    ''')
    # stdcall garrison(town record), living player formations only.
    guard = int(world_events['world_events']['exports']['we_guard_post'],16) if world_events else 0
    reserve = f'push dword ptr [esp+12]; call {guard};' if guard else ''
    garrison=code(f'''
      push esi; push edi; mov edx,[esp+12]; lea esi,[edx+0x50654];
      mov edi,15;
    scan: mov eax,[esi]; test eax,eax; jz next;
      cmp dword ptr [eax],1; jne next;
      cmp dword ptr [eax+0x14],0; je next;
      cmp dword ptr [eax+0x1c],0; jle next;
      mov eax,1; jmp done;
    next: add esi,4; dec edi; jnz scan; xor eax,eax; {reserve}
    done: pop edi; pop esi; ret 4
    ''')
    # At the hostile-town quest gate, replace the test for the six HQs only.
    # The EDI actor and EBX target are the original native ingress operands.
    ingress=code(f'''
      push ebx; push esi; mov esi,[ebx+0x7c]; mov eax,[edi+0x808]; test eax,eax; jz regular_ingress;
      cmp dword ptr [eax],1; jne regular_ingress; cmp dword ptr [eax+0x18],3; jne regular_ingress;
      pop esi; pop ebx; jmp 0x448410;
    regular_ingress: mov eax,esi;
      {f'push esi; call {imperial_eligible}; test eax,eax; jz ordinary; mov eax,[edi+0x808]; cmp dword ptr [eax],1; jne ordinary; mov eax,1; pop esi; pop ebx; ret 4; ordinary: mov eax,esi;' if imperial_eligible else ''}
      call {index}; cmp eax,6; jae stock;
      mov eax,[edi+0x808]; cmp dword ptr [eax],1; jne stock;
      push esi; call {eligible}; pop esi; pop ebx; ret 4;
    stock: pop esi; pop ebx; jmp {liberation}
    ''')
    patch(0x41b2b9,asm('call 0x448410',0x41b2b9),asm(f'call {ingress}',0x41b2b9))
    # Preserve the stock capacity check; only allow a civilian visit past the Caranto defenders.
    # Only after the real 15-slot defender scan and capacity check. Retain the
    # original outcome for all other cities, computer armies and civilians.
    siege=int(world_events['world_events']['exports'].get('we_siege_arrive','0'),16) if world_events else 0
    arrivals=f'''
      mov eax,[ebx+0x7c]; cmp dword ptr [eax+8],2; jb accept;
      push eax; push dword ptr [edi+0x808]; push esi; call {siege};
      test eax,eax; jnz 0x41b61f;
    ''' if siege else ''
    civilian_visit=code(f'''
      cmp ebp,15; jl check_civilian;
      {arrivals}
    accept: jmp 0x41b475;
    check_civilian:
      mov eax,[edi+0x808]; cmp dword ptr [eax],1; jne defended;
      cmp dword ptr [eax+0x18],3; jne defended;
      mov eax,[ebx+0x7c]; cmp dword ptr [eax+4],40; je accept;
    defended: jmp 0x41b336;
    ''')
    # The stock search skipped all aircraft, even the sole occupying force.
    # Old builds could leave a disposed defender in the extended town slots.
    # Clear its reference before either battle creation or native expulsion.
    air_defender=code(f"""
      cmp ebp,9; jb active;
      push eax; mov eax,[ecx];
      cmp dword ptr [eax+0x14],0; jne keep;
      cmp dword ptr [eax+0x1c],0; jne keep;
      mov dword ptr [ecx],0; pop eax; jmp skip;
    keep: pop eax;
    active:
      cmp eax,2; jne defend;
      mov eax,[edi+0x808]; cmp dword ptr [eax],1; jne skip;
      cmp dword ptr [eax+0x18],3; je skip;
      mov eax,[ebx+0x7c]; cmp dword ptr [eax+4],1; jb skip;
      cmp dword ptr [eax+4],62; ja hq_air;
      cmp dword ptr [eax+8],2; jb skip;
      cmp dword ptr [eax+8],11; ja skip;
      mov eax,[ecx]; cmp dword ptr [eax],12; jb skip;
      cmp dword ptr [eax],20; ja skip;
      cmp dword ptr [eax+0x14],0; je skip;
      cmp dword ptr [eax+0x1c],0; jle skip;
      jmp defend;
    hq_air:
      push edx; call {index}; pop edx; cmp eax,6; jae skip;
      mov eax,[ecx]; cmp dword ptr [eax+0x14],0; je skip;
      cmp dword ptr [eax+0x1c],0; jle skip;
      mov eax,[eax]; push edx; mov edx,[ebx+0x7c]; add eax,51; cmp eax,[edx+4]; pop edx; jne skip;
    defend: jmp 0x41b307;
    skip: jmp 0x41b2fe
    """)
    patch(0x41b2f9,bytes.fromhex('83f8027509'),asm(f'jmp {air_defender}',0x41b2f9))
    patch(0x41b32d,bytes.fromhex('83fd0f0f8d3f010000'),asm(f'jmp {civilian_visit}',0x41b32d)+bytes([0x90])*4)
    # Stock town attachment expels every other faction before inserting an army.
    # A civilian visit must preserve the defenders and the occupation flag.
    visitor_attach=code("""
      cmp dword ptr [ebp+4],40; jne original;
      cmp dword ptr [esi],1; jne original;
      cmp dword ptr [esi+0x18],3; jne original;
      jmp 0x438227;
    original: xor edi,edi; lea ebx,[ebp+0x50654]; jmp 0x438205;
    """)
    patch(0x4381fd,bytes.fromhex('33ff8d9d54060500'),asm(f'jmp {visitor_attach}',0x4381fd)+bytes([0x90])*3)
    # Reject a conflicting numbered berth before the world selection or actor is changed.
    berth=code("""
      mov eax,[esp+4]; cmp dword ptr [ecx+4],40; jne stock;
      cmp dword ptr [eax],1; jne stock; cmp dword ptr [eax+0x18],3; jne stock;
      mov edx,[eax+0x14]; dec edx; cmp edx,8; ja full;
      cmp dword ptr [ecx+edx*4+0x50654],0; jne full;
    stock: jmp 0x4381a0;
    full: xor eax,eax; ret 4;
    """)
    patch(0x41b311,asm('call 0x4381a0',0x41b311),asm(f'call {berth}',0x41b311))
    # Barracks, airfield and sortie pickers enumerate the same mixed town slots.
    # Hide uncommanded or foreign formations without changing town ownership.
    for site,original,army,empty,continuation in (
        (0x425214,'mov ecx,[eax+ecx]; cmp ecx,edx','ecx',0x42522d,0x42521b),
        (0x423874,'mov ecx,[eax+ecx]; cmp ecx,edx','ecx',0x42388d,0x42387b),
        (0x423ecb,'mov eax,[esi+eax]; test eax,eax','eax',0x423ef1,0x423ed2),
        (0x423f25,'mov edx,[eax]; test edx,edx; je 0x423f31','edx',0x423f31,0x423f2b),
    ):
        load=original.split(';')[0]
        dest=code(f"""
            {load}; test {army},{army}; jz {empty};
            cmp dword ptr [{army}],1; jne {empty};
            cmp dword ptr [{army}+0x34],0; je {empty};
            jmp {continuation}
        """)
        old=bytes.fromhex('8b0c083bca') if site in (0x425214,0x423874) else asm(original,site)
        if len(old)<5:
            old=asm(original+f'; je {empty}',site)
        patch(site,old,asm(f'jmp {dest}',site)+bytes([0x90])*(len(old)-5))
    site=0x423f4b
    original=asm('mov eax,[ecx+eax*4+0x50650]',site)
    pick=code("""
        mov eax,[ecx+eax*4+0x50650]; test eax,eax; jz done;
        cmp dword ptr [eax],1; jne invalid; cmp dword ptr [eax+0x34],0; jne done;
    invalid: xor eax,eax;
    done: jmp 0x423f52
    """)
    patch(site,original,asm(f'jmp {pick}',site)+bytes([0x90])*(len(original)-5))
    # Shared numbered / first-available selector used by town commands.
    sortie=code("""
        mov eax,[esp+4]; cmp dword ptr [ecx+4],40; jne stock;
        test eax,eax; jz first; cmp eax,9; ja missing;
        mov eax,[ecx+eax*4+0x50650]; test eax,eax; jz missing;
        cmp dword ptr [eax],1; jne missing; cmp dword ptr [eax+0x34],0;
        je missing; ret 4;
    first: lea edx,[ecx+0x50654]; mov ecx,9;
    scan: mov eax,[edx]; test eax,eax; jz advance; cmp dword ptr [eax],1;
        jne advance; cmp dword ptr [eax+0x34],0; jne found;
    advance: add edx,4; loop scan;
    missing: xor eax,eax;
    found: ret 4;
    stock: test eax,eax; jmp 0x438ea6
    """)
    patch(0x438ea0,bytes.fromhex('8b44240485c0'),asm(f'jmp {sortie}',0x438ea0)+bytes([0x90]))
    # A second gate in the actual attachment routine prevents bypass by an
    # empty HQ or by entering through another UI path. Ordinary towns untouched.
    attach=code(f'''
      push ebp; mov ebp,esp; push ebx; push esi; push edi;
      mov edi,ecx; mov esi,[ebp+8]; mov ebx,[ebp+12];
      mov eax,[esi+0x808]; cmp dword ptr [eax],1; jne stock;
      cmp dword ptr [eax+0x18],3; je stock;
      mov eax,[ebx+0x7c]; call {index}; cmp eax,6; jae stock;
      push eax; push dword ptr [ebx+0x7c]; call {garrison};
      test eax,eax; jnz accepted;
      push dword ptr [ebx+0x7c]; call {eligible}; test eax,eax; jz refused;
    accepted: pop eax;
      push eax; push ebx; push esi; mov ecx,edi; call 0x421050;
      mov edx,eax; pop ecx; test edx,edx; jz returnresult;
      call {init}; bts dword ptr [{OCCUPIED_ADDR}],ecx;
    returnresult: mov eax,edx; jmp done;
    refused: pop eax;
    denied: xor eax,eax; jmp done;
    stock: push ebx; push esi; mov ecx,edi; call 0x421050;
    done: pop edi; pop esi; pop ebx; pop ebp; ret 8
    ''')
    for a in (0x41ae08,0x41b47a,0x41b386,0x430053):
        patch(a,asm('call 0x421050',a),asm(f'call {attach}',a))
    # Existing Black Crow field armies may counterattack even while their HQ
    # is occupied. Never generate armies inside a player-held headquarters.
    counterattack=code(f'''
      push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,24;
      mov ebx,ecx; mov eax,[ebp+8]; test eax,eax; jz done;
      mov esi,[eax+0x7c]; test esi,esi; jz done;
      cmp dword ptr [esi+4],66; jne done;
      cmp dword ptr [esi+8],15; jne done;
      mov [esp],eax; mov [esp+4],esi;
      mov edx,[0x48d388]; sub edx,[eax+0x24]; cmp edx,144; jb done;
      push esi; call {garrison}; test eax,eax; jz scan;
      mov eax,[esp]; mov edx,[0x48d388]; mov [eax+0x24],edx;
    scan: mov dword ptr [esp+8],0;
    army: mov edx,[esp+8]; mov edi,[ebx+edx*4+0xac]; test edi,edi; jz nextarmy;
      mov eax,[edi+0x808]; test eax,eax; jz nextarmy;
      cmp dword ptr [eax],15; jne nextarmy;
      mov edx,[esp+4]; cmp [eax+4],edx; jne nextarmy;
      cmp dword ptr [eax+0x14],0; je nextarmy;
      cmp dword ptr [eax+0x1c],0; jle nextarmy;
      cmp dword ptr [eax+8],0; jne nextarmy;
      cmp dword ptr [edi+0x14],0; je nextarmy;
      cmp dword ptr [edi+0x50],0; jne nextarmy;
      mov esi,[esp+4]; test byte ptr [esi+0x10],1; jnz cities;
      push esi; call {garrison}; test eax,eax; jnz cities;
      mov eax,[esp]; jmp order;
    cities: mov dword ptr [esp+12],0; mov dword ptr [esp+16],0x7fffffff;
      mov dword ptr [esp+20],0;
    city: mov edx,[esp+20]; mov esi,[ebx+edx*4+0x23c]; test esi,esi; jz nextcity;
      mov eax,[esi+0x7c]; test eax,eax; jz nextcity;
      cmp dword ptr [eax+4],62; ja nextcity;
      cmp dword ptr [eax+8],1; je nextcity;
      test byte ptr [eax+0x10],2; jnz nextcity;
      push eax; call {garrison}; test eax,eax; jz nextcity;
      mov eax,[esi+0x34]; sub eax,[edi+0x34]; cdq; xor eax,edx; sub eax,edx;
      mov ecx,eax; mov eax,[esi+0x38]; sub eax,[edi+0x38]; cdq; xor eax,edx; sub eax,edx;
      add eax,ecx; cmp eax,[esp+16]; jae nextcity;
      mov [esp+16],eax; mov [esp+12],esi;
    nextcity: inc dword ptr [esp+20]; cmp dword ptr [esp+20],100; jb city;
      mov eax,[esp+12]; test eax,eax; jz nextarmy;
    order: push eax; mov ecx,edi; mov edx,[edi]; call dword ptr [edx+8];
    nextarmy: inc dword ptr [esp+8]; cmp dword ptr [esp+8],100; jb army;
    done: add esp,24; pop edi; pop esi; pop ebx; pop ebp; ret 4
    ''')
    ai=code(f'''
      pushfd; pushad; mov ebx,[esp+40];
      push ebx; call {counterattack};
      test ebx,ebx; jz stock;
      mov esi,[ebx+0x7c]; test esi,esi; jz stock; mov eax,esi;
      call {index}; cmp eax,6; jae stock;
      push esi; call {garrison}; test eax,eax; jz stock;
      popad; popfd; ret 4;
    stock: popad; popfd; sub esp,0x40; push ebx; push ebp; jmp 0x421805
    ''')
    patch(0x421800,asm('sub esp,0x40;push ebx;push ebp',0x421800),asm(f'jmp {ai}',0x421800))
    # stdcall revenue(): one award per calendar month, inside the native month
    # accounting function before its cash snapshot. Never pays without garrison.
    revenue=code(f'''
      pushad; call {init};
      mov eax,[0x48d388]; xor edx,edx; mov ecx,720; div ecx; inc eax;
      cmp [{MONTH_ADDR}],eax; je done; mov [{MONTH_ADDR}],eax;
      mov esi,[0x48c3d8]; test esi,esi; jz done; add esi,0x23c;
      mov edi,100; xor ebx,ebx;
    town: mov eax,[esi]; test eax,eax; jz next;
      mov ebp,[eax+0x7c]; test ebp,ebp; jz next;
      mov eax,ebp; call {index}; cmp eax,6; jae next;
      push eax; push ebp; call {garrison}; pop ecx; test eax,eax; jz lost;
      bts dword ptr [{OCCUPIED_ADDR}],ecx;
      add ebx,150000; jmp next;
    lost: btr dword ptr [{OCCUPIED_ADDR}],ecx;
    next: add esi,4; dec edi; jnz town;
      mov ecx,0x48d380; call 0x4466e0;
      cmp eax,1; je double_tribute; cmp eax,7; jne pay;
    double_tribute: add ebx,ebx;
    pay:
      mov eax,[0x46e5d8]; cmp eax,2000000000; jge done;
      add eax,ebx; cmp eax,2000000000; jle store; mov eax,2000000000;
    store: mov [0x46e5d8],eax;
    done: popad; ret
    ''')
    month_hook=code(f'call {revenue};mov eax,[0x46e5dc];jmp 0x430170')
    patch(0x43016b,asm('mov eax,[0x46e5dc]',0x43016b),asm(f'jmp {month_hook}',0x43016b))
    # The ending marker is not a balance. Skip the bank before its voice,
    # greeting and amount dialog, but use the same payroll and research bonus.
    snapshot='mov [esp+0x28],ecx; mov [esp+0x2c],ebp'
    visit=code(f'''
      {snapshot}; test ebp,ebp; jnz outstanding;
      xor esi,esi; jmp 0x4301fb;
    outstanding: test eax,eax; jmp 0x43019f
    ''')
    patch(0x430197,asm(snapshot,0x430197),asm(f'jmp {visit}',0x430197)+b'\x90'*3)
    # EBP is now wages, ESI the repayment. The common secretary report also
    # performs the final cash deduction and checks for bankruptcy.
    salary=s('이번 달 결산입니다.@n병사들의 급료로 %d겔더를 지급했습니다.@w')
    prompt='push ebp; push 0x46e504'
    statement=code(f'''
      cmp dword ptr [esp+0x2c],0; jne collection;
      mov eax,{salary}; jmp 0x43036e;
    collection: {prompt}; jmp 0x43020f
    ''')
    patch(0x430209,asm(prompt,0x430209),asm(f'jmp {statement}',0x430209)+b'\x90')
    # Debt-free ending is shown once. Continue ordinary month-end processing
    # thereafter, including wages and insolvency rules; no fabricated new debt.
    debt=code(f'''
      pushfd; push eax; call {init};
      cmp dword ptr [{DEBT_ADDR}],1; je continued;
      mov dword ptr [{DEBT_ADDR}],1;
      pop eax; popfd; mov dword ptr [0x48d398],0; jmp 0x43030f;
    continued: pop eax; popfd; jmp 0x430348
    ''')
    patch(0x430305,asm('mov dword ptr [0x48d398],0',0x430305),asm(f'jmp {debt}',0x430305)+b'\x90'*5)
    patch(0x43031e,asm('jmp 0x430661',0x43031e),asm('jmp 0x430348',0x43031e)+b'\x90'*3)
    # EAX=machine ID, return boolean. Historic saves gain unlocks from actual
    # success evidence; initial refusals with the same ending value stay locked.
    unlock=code(f'''
      cmp eax,17; je mk1; cmp eax,18; je mk2; cmp eax,19; je dragon;
      cmp eax,20; je land; cmp eax,21; je fortress; jmp no;
    mk1: cmp dword ptr [{BASE+10*4}],6; jl no;
      cmp dword ptr [{BASE+10*4}],10; jg no; jmp yes;
    mk2: cmp dword ptr [{BASE+10*4}],10; je yes; jmp no;
    dragon: cmp dword ptr [{BASE+5*4}],10; jne no;
      cmp dword ptr [{BASE+20*4}],1; jne no;
      cmp dword ptr [{BASE+21*4}],1; je yes; jmp no;
    land: cmp dword ptr [{BASE+9*4}],10; je yes; jmp no;
    fortress: cmp dword ptr [{BASE+11*4}],10; je yes;
    no: xor eax,eax; ret;
    yes: mov eax,1; ret
    ''')
    table=arr([x for ident,name,iron,oil,gold,condition in BOSSES
               for x in (ident,s(name),iron,oil,gold,s(condition))])
    # stdcall manufacture(formation, table row). One giant in an otherwise
    # empty armored formation; its existing commander is the stock driver.
    manufacture=code(f'''
      push ebp; mov ebp,esp; push ebx; push esi; push edi;
      mov ebx,[ebp+8]; mov esi,[ebp+12];
      cmp esi,{table}; jb invalid; cmp esi,{table+4*24}; ja invalid;
      mov eax,esi; sub eax,{table}; xor edx,edx; mov ecx,24; div ecx;
      test edx,edx; jnz invalid;
      mov eax,[esi]; call {unlock}; test eax,eax; jz locked;
      test ebx,ebx; jz invalid; cmp dword ptr [ebx],1; jne invalid;
      mov ecx,1; cmp dword ptr [esi],19; jne category;
      mov ecx,2;
    category: cmp [ebx+0x18],ecx; jne invalid;
      cmp dword ptr [ebx+0x14],1; jl invalid;
      cmp dword ptr [ebx+0x14],9; jg invalid;
      mov eax,[ebx+4]; test eax,eax; jz invalid;
      cmp dword ptr [eax+4],1; jne invalid;
      cmp [ebx+8],eax; jne invalid;
      cmp dword ptr [ebx+0x1c],1; jne invalid;
      mov edi,[ebx+0x34]; test edi,edi; jz invalid;
      cmp [ebx+0xfc],edi; jne invalid;
      mov ecx,10; cmp dword ptr [esi],19; jne crewclass; mov ecx,9;
    crewclass: cmp [edi+0x38],ecx; jne invalid;
      cmp dword ptr [edi+4],0; jne invalid;
      cmp dword ptr [edi+0x54],0; jle invalid;
      lea edx,[ebx+0x3c]; mov ecx,9;
    slots: cmp dword ptr [edx],0; jne invalid; add edx,4; loop slots;
      mov eax,[esi+8]; cmp [0x46e5dc],eax; jl poor;
      mov eax,[esi+12]; cmp [0x46e5e0],eax; jl poor;
      mov eax,[esi+16]; cmp [0x46e5d8],eax; jl poor;
      mov ecx,[0x4880f0]; test ecx,ecx; jz invalid;
      push dword ptr [esi]; call 0x416660; test eax,eax; jz invalid;
      push eax; push 0; push edi; push eax; call 0x4168b0; add esp,12; pop edx;
      cmp dword ptr [edx+4],21; jne mobile; mov dword ptr [edx+0x88],12;
    mobile:
      mov dword ptr [edx],1; mov [ebx+0x4c],edx;
      inc dword ptr [ebx+0x20]; cmp dword ptr [edx+8],0; jne counts;
      inc dword ptr [ebx+0x24];
    counts: push ebx; call 0x421160;
      mov eax,[esi+8]; sub [0x46e5dc],eax;
      mov eax,[esi+12]; sub [0x46e5e0],eax;
      mov eax,[esi+16]; sub [0x46e5d8],eax;
      mov eax,1; jmp done;
    poor: mov eax,2; jmp done;
    locked: mov eax,3; jmp done;
    invalid: xor eax,eax;
    done: pop edi; pop esi; pop ebx; pop ebp; ret 8
    ''')
    # Reuse the exact stored instance rather than manufacturing a replacement.
    # Inventory ownership is proved by traversing the native pointer list.
    stored=code('''
      push esi; push edi; mov edx,[esp+12]; mov ecx,[esp+16];
      test edx,edx; jz no; cmp dword ptr [edx+4],1; jne no;
      cmp ecx,17; jb no; cmp ecx,21; ja no;
      mov edi,[edx+0x50a64]; test edi,edi; jz no;
      mov esi,[edi]; mov edx,10000;
    scan: cmp esi,edi; je no; test esi,esi; jz no;
      mov eax,[esi+8]; test eax,eax; jz next;
      cmp [eax+4],ecx; je found;
    next: mov esi,[esi]; dec edx; jnz scan;
    no: xor eax,eax; jmp done;
    found: mov eax,esi;
    done: pop edi; pop esi; ret 8
    ''')
    reassign=code(f'''
      push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,8;
      mov ebx,[ebp+8]; test ebx,ebx; jz invalid;
      cmp dword ptr [ebx],1; jne invalid;
      mov eax,[ebx+4]; test eax,eax; jz invalid;
      cmp dword ptr [eax+4],1; jne invalid;
      cmp [ebx+8],eax; jne invalid; mov [esp],eax;
      cmp dword ptr [ebx+0x14],1; jl invalid;
      cmp dword ptr [ebx+0x14],9; jg invalid;
      push dword ptr [ebp+12]; push eax; call {stored}; test eax,eax; jz invalid;
      mov [esp+4],eax; mov esi,[eax+8];
      cmp dword ptr [esi+0x54],0; jle invalid;
      cmp dword ptr [esi+0x8c],0; jne invalid;
      cmp dword ptr [esi+0x90],0; jne invalid;
      mov ecx,1; cmp dword ptr [esi+4],19; jne type; mov ecx,2;
    type: cmp [ebx+0x18],ecx; jne invalid;
      cmp dword ptr [ebx+0x1c],1; jne invalid;
      cmp dword ptr [ebx+0x20],0; jne invalid;
      mov edi,[ebx+0x34]; test edi,edi; jz invalid;
      cmp [ebx+0xfc],edi; jne invalid;
      cmp dword ptr [edi+4],0; jne invalid;
      cmp dword ptr [edi+0x54],0; jle invalid;
      mov ecx,10; cmp dword ptr [esi+4],19; jne crew; mov ecx,9;
    crew: cmp [edi+0x38],ecx; jne invalid;
      lea edx,[ebx+0x3c]; mov ecx,9;
    slots: cmp dword ptr [edx],0; jne invalid; add edx,4; loop slots;
      mov eax,[esp]; cmp dword ptr [eax+0x50a68],0; jle invalid;
      push 0; push edi; push esi; call 0x4168b0; add esp,12;
      mov edx,[esp+4]; mov eax,[edx]; mov ecx,[edx+4];
      mov [ecx],eax; mov [eax+4],ecx;
      mov eax,[esp]; dec dword ptr [eax+0x50a68];
      mov [ebx+0x4c],esi; mov dword ptr [esi],1;
      inc dword ptr [ebx+0x20]; cmp dword ptr [esi+8],0; jne speed;
      inc dword ptr [ebx+0x24];
    speed: cmp dword ptr [esi+4],21; jne mobile; mov dword ptr [esi+0x88],12;
    mobile: push ebx; call 0x421160;
      push dword ptr [esp+4]; call 0x4500e6; add esp,4;
      mov eax,1; jmp done;
    invalid: xor eax,eax;
    done: add esp,8; pop edi; pop esi; pop ebx; pop ebp; ret 8
    ''')
    title=s('포룸 특수병기 제작')
    # The two native pages share a five-model catalogue. Keeping each page's
    # original choice indices also preserves keyboard selection and Cancel.
    catalogue=[]
    details=[]
    for ident,name,iron,oil,gold,condition in BOSSES:
        crew='항공 군단 / 파일럿' if ident==19 else '장갑 군단 / 드라이버'
        labels=('잠김','해금','보관')
        catalogue.extend(s(f'[{label}] {name}') for label in labels)
        details.extend((
            s(f'{name} / 설계 미해금@N해금 조건  {condition}@w'),
            s(f'{name} / {crew}@N제작비  철 {iron} / 석유 {oil} / 금 {gold:,}@N포룸에 군단장만 있는 군단이 필요합니다.@w'),
            s(f'{name} / {crew}@N정비창에 보관 중입니다. 재배치는 무료입니다.@N포룸에 군단장만 있는 군단이 필요합니다.@w'),
        ))
    labels_table=arr(catalogue)
    details_table=arr(details)
    next_page=s('다음 / 포트레스 / 닫기')
    previous_page=s('이전 목록')
    close=s('닫기')
    workshop_scene=24
    # The five cards follow the rework battle sprite manifest (IDs 17..21, a..e).
    model_art=arr([29+ident-17 for ident,*_ in BOSSES])
    confirm=arr([s('자원 사용 후 제작 및 배치'),s('취소')])
    reassign_confirm=arr([s('보관 중인 병기 재배치 (무료)'),s('취소')])
    result=arr([s('포룸 주둔 군단을 확인하세요. 해당 병과의 군단장만 남기고 병사와 차량을 빼 주세요. 보관 병기는 정비와 조종사 상태도 확인하세요.@w'),
                s('선택한 군단에 병기를 배치했습니다.@w'),
                s('철, 석유 또는 금이 부족합니다.@w'),s('이벤트 해금 조건을 확인하세요.@w')])
    main=code(f'''
      push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,600;
      mov edi,esp;
    list: xor ebx,ebx; mov esi,{table};
    catalogue: mov eax,[ebp+8]; cmp dword ptr [eax],0x462738; jne check_unlock;
      push dword ptr [esi]; push dword ptr [eax+0x50]; call {stored};
      test eax,eax; jz check_unlock; mov eax,2; jmp status;
    check_unlock: mov eax,[esi]; call {unlock};
    status: mov [edi+556+ebx*4],eax; lea edx,[ebx+ebx*2]; add edx,eax;
      mov edx,[{labels_table}+edx*4]; mov [edi+524+ebx*4],edx;
      inc ebx; add esi,24; cmp ebx,5; jb catalogue;
      mov [edi+544],edx; mov dword ptr [edi+540],{next_page};
      mov dword ptr [edi+548],{previous_page}; mov dword ptr [edi+552],{close};
      lea eax,[edi+524]; push {workshop_scene}; push 5; push eax; push dword ptr [ebp+8]; call {select};
      cmp eax,4; jb row; cmp eax,4; jne done;
      lea eax,[edi+544]; push {workshop_scene}; push 3; push eax; push dword ptr [ebp+8]; call {select};
      cmp eax,1; je list; test eax,eax; jnz done; mov eax,4;
    row: mov ebx,[edi+556+eax*4]; mov [edi+516],ebx;
      mov edx,[{model_art}+eax*4]; mov [edi+520],edx;
      imul esi,eax,24; add esi,{table}; lea ecx,[eax+eax*2]; add ecx,ebx;
      push edx; push dword ptr [{details_table}+ecx*4]; push {title}; push dword ptr [ebp+8]; call {speech};
      test ebx,ebx; jz list;
    choosearmy: mov eax,[ebp+8]; cmp dword ptr [eax],0x462738; jne invalid;
      mov eax,[eax+0x50]; test eax,eax; jz invalid;
      cmp dword ptr [eax+4],1; jne invalid;
      mov ebx,eax; xor ecx,ecx;
    find: mov eax,[ebx+ecx*4+0x50654]; test eax,eax; jz next;
      cmp dword ptr [eax],1; jne next;
      mov edx,1; cmp dword ptr [esi],19; jne findtype; mov edx,2;
    findtype: cmp [eax+0x18],edx; jne next;
      cmp dword ptr [eax+0x1c],1; jne next; cmp dword ptr [eax+0x20],0; jne next;
      mov edx,[eax+0x34]; test edx,edx; jz next;
      push ecx; mov ecx,10; cmp dword ptr [esi],19; jne findcrew; mov ecx,9;
    findcrew: cmp [edx+0x38],ecx; pop ecx; jne next;
      mov [edi+512],eax; jmp ask;
    next: inc ecx; cmp ecx,9; jl find;
    invalid: xor eax,eax; jmp message;
    ask: mov eax,[edi+512]; push dword ptr [eax+0x14];
      push {s('포룸의 제%d군단에 병기를 배치합니다.@w')}; push edi;
      call dword ptr [0x46019c]; add esp,12;
      push dword ptr [edi+520]; push edi; push {title}; push dword ptr [ebp+8]; call {speech};
      mov eax,{confirm}; cmp dword ptr [edi+516],2; jne confirmation;
      mov eax,{reassign_confirm};
    confirmation: push dword ptr [edi+520]; push 2; push eax; push dword ptr [ebp+8]; call {select};
      test eax,eax; jnz list;
      cmp dword ptr [edi+516],2; jne create;
      push dword ptr [esi]; push dword ptr [edi+512]; call {reassign}; jmp message;
    create: push esi; push dword ptr [edi+512]; call {manufacture};
    message: push dword ptr [edi+520]; push dword ptr [eax*4+{result}]; push {title};
      push dword ptr [ebp+8]; call {speech}; jmp list;
    done: add esp,600; pop edi; pop esi; pop ebx; pop ebp; ret 4
    ''')
    command=int(world_events["world_events"]["exports"]["we_forum_command"],16) if world_events else 0
    city_services=int(world_events['world_events']['exports']['we_city_services'],16) if world_events else 0
    hotkey=code(f'''
      pushfd; pushad;
      cmp dword ptr [0x4880e0],0; jne done;
      mov edi,[esi+0x18]; test edi,edi; jz done;
      cmp dword ptr [edi],0x462738; je dispatch;
      cmp dword ptr [edi],0x461954; jne done;
    dispatch:
      cmp dword ptr [0x48c3d8],0; je done;
      {f'push edi; call {world_tick}; test eax,eax; jnz done;' if world_tick else ''}
      {f'call {imperial_seed};' if imperial_seed else ''}
      {f'call {black_power_restore};' if black_power_restore else ''}
      {f'push edi; call {process}; test eax,eax; jnz done;' if process else ''}
      cmp dword ptr [edi],0x462738; jne done;
      mov ecx,[0x487f3c]; test ecx,ecx; jz done;
      {f"push 1; push 0x75; call 0x406390; test eax,eax; jz check_city; push edi; call {command}; jmp done; check_city: mov ecx,[0x487f3c];" if command else ""}
      {f"push 1; push 0x76; call 0x406390; test eax,eax; jz stock_key; push edi; call {city_services}; jmp done; stock_key: mov ecx,[0x487f3c];" if city_services else ""}
      push 1; push 0x78; call 0x406390; test eax,eax; jz done;
      push edi; call {main};
    done: popad; popfd; mov ecx,[0x487f3c]; jmp 0x40a461
    ''')
    patch(0x40a45b,asm('mov ecx,[0x487f3c]',0x40a45b),asm(f'jmp {hotkey}',0x40a45b)+b'\x90')
    return dict(campaign=dict(init=hex(init),eligible=hex(eligible),index=hex(index),garrison=hex(garrison),
        ingress=hex(ingress),attach=hex(attach),ai=hex(ai),counterattack=hex(counterattack),revenue=hex(revenue),debt=hex(debt),
        unlock=hex(unlock),stored=hex(stored),reassign=hex(reassign),manufacture=hex(manufacture),table=hex(table),main=hex(main),hotkey=hex(hotkey),
        monthly_tribute=150000,seasonal_tribute_months=[1,7],seasonal_tribute=300000,bosses=BOSSES,reserved_globals=[94,95,96,97],
        endings='Victory and debt-free movies retained; return to world instead of title. Failure endings unchanged.'))

