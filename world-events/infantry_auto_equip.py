"""Auto-equip empty weapon and medal slots when the equipment window binds."""
# Bindings carrying an army: initial inventory, army selection, equipment
# transfer, individual equipment window. Null-only detach calls stay native.
SITES = {
    0x4188d4: 0x418980,
    0x427c3f: 0x418980,
    0x429559: 0x418980,
    0x42db56: 0x418980,
    0x41c2c9: 0x42dad0,
}


def emit(put, asm, address, patch, disabled=0):
    disabled=disabled or put(asm("xor eax,eax;ret",address()))
    helper = put(asm(f'''
      push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,8;
      call {disabled}; test eax,eax; jnz done; mov edi,[ebp+8]; test edi,edi; jz done;
      cmp dword ptr [edi],1; jne done;
      cmp dword ptr [edi+0x18],0; jne done;
      cmp dword ptr [edi+0x14],1; jb done;
      cmp dword ptr [edi+0x14],9; ja done;
      mov dword ptr [ebp-16],0;
      lea ebx,[edi+0x1a4]; mov dword ptr [ebp-20],80;
    item:
      mov eax,[ebx]; test eax,eax; jz next_item;
      mov edx,[ebx+0x24]; cmp edx,0; je weapon;
      cmp edx,1; jne next_item; cmp dword ptr [ebp-16],2; jb next_item;
      jmp find;
    weapon:
      test dword ptr [ebx+0x2c],0x3f00; jz restricted;
      cmp dword ptr [ebp-16],1; jne next_item; jmp find;
    restricted:
      cmp dword ptr [ebp-16],0; jne next_item;
    find:
      xor esi,esi;
    candidate:
      cmp esi,81; jb roster;
      mov eax,[edi+esi*4-0x110]; jmp inspect;
    roster:
      mov eax,[edi+esi*4+0x60];
    inspect:
      test eax,eax; jz skip;
      cmp dword ptr [eax+4],0; jne skip;
      cmp dword ptr [eax+0x54],0; jle skip;
      mov ecx,[eax+0x44]; test [ebx+0x2c],ecx; jz skip;
      cmp dword ptr [ebx+0x24],1; jne weapon_check;
      xor edx,edx;
      cmp dword ptr [eax+0x1c0],0; je counted0;
      cmp dword ptr [eax+0x1e4],1; jne counted0;
      inc edx;
    counted0:
      cmp dword ptr [eax+0x2cc],0; je counted1;
      cmp dword ptr [eax+0x2f0],1; jne counted1;
      inc edx;
    counted1:
      cmp dword ptr [eax+0x3d8],0; je counted2;
      cmp dword ptr [eax+0x3fc],1; jne counted2;
      inc edx;
    counted2:
      add edx,2; cmp edx,[ebp-16]; jne skip;
      jmp medal;
    weapon_check:
      cmp dword ptr [eax+0x38],14; jne normal;
      cmp dword ptr [ebx],83; jne skip; jmp compatible;
    normal:
      cmp dword ptr [ebx],83; je skip;
    compatible:
      xor edx,edx;
      cmp dword ptr [eax+0xb4],0; jne skip; jmp equip;
    skip:
      jmp next_soldier;

    medal:
      mov edx,1; lea ecx,[eax+0x1c0];
      cmp dword ptr [ecx],0; je equip;
      inc edx; cmp dword ptr [ecx+0x10c],0; je equip;
      inc edx; cmp dword ptr [ecx+0x218],0; jne next_soldier;
    equip:
      push ebx; push edx; push eax; call 0x415aa0; add esp,12;
      test eax,eax; jne next_soldier;
      mov dword ptr [ebx],0; jmp next_item;
    next_soldier:
      inc esi; cmp esi,83; jb candidate;
    next_item:
      add ebx,0x10c; dec dword ptr [ebp-20]; jnz item;
      inc dword ptr [ebp-16]; cmp dword ptr [ebp-16],5; jb reset;
    done:
      add esp,8; pop edi; pop esi; pop ebx; pop ebp; ret 4;
    reset:
      lea ebx,[edi+0x1a4]; mov dword ptr [ebp-20],80; jmp item;
    ''',address()))
    hooks = {}
    for site, native in SITES.items():
        hook=put(asm(f'''
          pushfd; pushad;
          push dword ptr [esp+40]; call {helper};
          popad; popfd; jmp {native}
        ''',address()))
        patch(site,asm(f'call {native}',site),asm(f'call {hook}',site))
        hooks[hex(site)] = hex(hook)
    return dict(hooks=hooks,helper=hex(helper))
