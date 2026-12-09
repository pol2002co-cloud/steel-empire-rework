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


def emit(put, asm, address, patch):
    helper = put(asm('''
      push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,8;
      mov edi,[ebp+8]; test edi,edi; jz done;
      cmp dword ptr [edi],1; jne done;
      cmp dword ptr [edi+0x18],0; jne done;
      cmp dword ptr [edi+0x14],1; jb done;
      cmp dword ptr [edi+0x14],9; ja done;
      mov dword ptr [ebp-16],0;
      lea ebx,[edi+0x1a4]; mov dword ptr [ebp-20],80;
    item:
      mov eax,[ebx]; test eax,eax; jz next_item;
      mov edx,[ebx+0x24]; cmp edx,0; je weapon;
      cmp edx,1; jne next_item; cmp dword ptr [ebp-16],1; jne next_item;
      jmp find;
    weapon:
      test dword ptr [ebx+0x2c],0x3f00; jz restricted;
      cmp dword ptr [ebp-16],1; jne next_item; jmp find;
    restricted:
      cmp dword ptr [ebp-16],0; jne next_item;
    find:
      xor esi,esi;
    soldier:
      mov eax,[edi+esi*4+0x60]; test eax,eax; jz next_soldier;
      cmp dword ptr [eax+4],0; jne next_soldier;
      cmp dword ptr [eax+0x54],0; jle next_soldier;
      mov ecx,[eax+0x44]; test [ebx+0x2c],ecx; jz next_soldier;
      xor edx,edx; cmp dword ptr [ebx+0x24],0; jne medal;
      cmp dword ptr [eax+0xb4],0; jne next_soldier; jmp equip;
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
      inc esi; cmp esi,81; jb soldier;
    next_item:
      add ebx,0x10c; dec dword ptr [ebp-20]; jnz item;
      inc dword ptr [ebp-16]; cmp dword ptr [ebp-16],2; jb reset;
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
