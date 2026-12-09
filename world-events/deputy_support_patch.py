DEPUTY_SITES = (
    (0x43d944, 'mov edx,[eax+0x74]; mov [ecx+0x8c],edx', 'ecx'),
    (0x43f57c, 'mov edx,[eax+0x60]; mov [esi+0x84],edx', 'esi'),
)


def emit(put, asm, address, patch):
    support = put(asm('''
      mov ecx,[esp+4]; mov edx,[ecx+8]; test edx,edx; jz done;
      cmp dword ptr [edx],1; jne done;
      mov eax,[edx+0x38]; test eax,eax; jz done;
      cmp eax,[edx+0x34]; je done;
      cmp dword ptr [eax+4],0; jne done;
      cmp dword ptr [eax+0x54],0; jle done;
      cmp dword ptr [ecx+0x38],2; jne science;
      mov edx,[eax+0x7c]; or [ecx+0x3c],edx;
      mov edx,[eax+0x80]; or [ecx+0x40],edx;
    science:
      mov edx,[ecx+8]; mov edx,[edx+0x18]; dec edx; cmp edx,1; ja done;
      cmp dword ptr [eax+0x38],8; jne done;
      add dword ptr [ecx+0x6c],10;
    done: and dword ptr [ecx+0x40],0xbfffffff; ret 4;
    ''', address()))
    for site, original, actor in DEPUTY_SITES:
        target = put(asm(f'''
          pushfd; pushad; push {actor}; call {support}; popad; popfd;
          {original}; jmp {site+9};
        ''', address()))
        patch(site, asm(original,site), asm(f'jmp {target}',site)+bytes([0x90])*4)

    # Fifth command (charm): retain the game's one roll per eligible enemy.
    charm = put(asm("""
      lea eax,[edi+edi*4]; push ecx; mov ecx,[esi+0x4c];
      test ecx,ecx; jz compare; cmp dword ptr [ecx],1; jne compare;
      mov ecx,[ecx+0x38]; test ecx,ecx; jz compare;
      cmp dword ptr [ecx+0x38],13; jne compare;
      cmp dword ptr [ecx+4],0; jne compare;
      cmp dword ptr [ecx+0x54],0; jle compare;
      add eax,15; cmp eax,94; jbe compare; mov eax,94;
    compare: pop ecx; cmp edx,eax; jmp 0x43c205
    """,address()))
    patch(0x43c200,bytes.fromhex('8d04bf3bd0'),asm(f'jmp {charm}',0x43c200))
