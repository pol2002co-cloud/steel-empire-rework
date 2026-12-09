"""Repeat native unit and projectile updates while retaining one input pass."""
def emit(put,asm,address,patch,state):
    def hook(site,original,body):
        code=put(asm(body,address()))
        old=asm(original,site)
        patch(site,old,asm(f'jmp {code}',site)+b'\x90'*(len(old)-5))

    import struct
    speeds=put(struct.pack('<3I',1,6,10))
    # 0 is planning, 4 executes the orders and 6 drains outstanding effects.
    # The stock action and round clocks belong to the whole simulation tick.
    # Keep our two locals above the native scratch area, including on re-entry.
    patch(0x43c470,asm("sub esp,0x104",0x43c470),asm("sub esp,0x10c",0x43c470))
    for site in (0x43c9a2,0x43c9bc,0x43c9d2):
        patch(site,asm("add esp,0x104",site),asm("add esp,0x10c",site))
    hook(0x43c47c,"call 0x439b50",f"""
        pushad; mov edi,0x71;
      keys: push edi; call dword ptr [0x460194]; test ax,0x8000; jz nextkey;
        mov ebx,[{speeds}+edi*4-0x1c4]; mov [{state}],ebx;
      nextkey: inc edi; cmp edi,0x74; jb keys;
        mov edx,[esi+0x1d8]; mov [esp+32+0x118],edx;
        test edx,edx; jz speed; cmp edx,4; je speed; cmp edx,6; jne single;
      speed: mov eax,[{state}]; cmp eax,6; je count; cmp eax,10; je count;
      single: mov eax,1;
      count: mov [esp+32+0x114],eax; popad;
        mov ecx,esi; call 0x439b50; jmp 0x43c481
    """)
    hook(0x43c7a9,"call 0x413bf0","""
        dec dword ptr [esp+0x114]; jz done;
        mov eax,[esi+0x1d8]; cmp eax,[esp+0x118]; jne done;
        mov ecx,esi; call 0x439b50; jmp 0x43c481;
      done: mov ecx,esi; call 0x413bf0; jmp 0x43c7ae
    """)
    # A missing image leaves the renderer enabled with an empty data buffer.
    hook(0x4077b9,'mov edx,[edi+0x824]',"""
        cmp dword ptr [edi+0x814],0; je empty;
        cmp dword ptr [edi+0x808],0x78a; jb empty;
        mov edx,[edi+0x824]; test edx,edx; jz empty;
        cmp dword ptr [edi+0x828],0; je empty;
        jmp 0x4077bf;
    empty: jmp 0x407a33
    """)

    labels=[put(x+b'\0') for x in (b'x1',b'x6',b'x10')]
    hook(0x43ccd0,'call 0x403a90',f"""
        pushad; mov edi,ecx; mov eax,[{state}]; mov edx,{labels[0]};
        cmp eax,6; jne four; mov edx,{labels[1]}; jmp draw;
    four: cmp eax,10; jne draw; mov edx,{labels[2]};
    draw: mov ebx,[edi+0x74]; mov dword ptr [edi+0x74],6;
        mov eax,[esi+0xc]; sub eax,32; push edx; push 8; push eax;
        call 0x403bd0; mov [edi+0x74],ebx; popad; call 0x403a90; jmp 0x43ccd5
    """)
