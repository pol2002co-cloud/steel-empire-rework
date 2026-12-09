"""Repeat native unit and projectile updates while retaining one input pass."""
def emit(put,asm,address,patch,state):
    def hook(site,original,body):
        code=put(asm(body,address()))
        old=asm(original,site)
        patch(site,old,asm(f'jmp {code}',site)+b'\x90'*(len(old)-5))

    import struct
    speeds=put(struct.pack('<3I',1,6,10))
    # Reserve a private copy of the loop local and a remaining-pass counter.
    hook(0x43c595,'lea ebp,[esi+0x36c]',f"""
        sub esp,24; pushad;
        cmp dword ptr [esi+0x1d8],0; jne single;
        mov edi,0x71;
    keys: push edi; call dword ptr [0x460194]; test ax,0x8000; jz nextkey;
        mov ebx,[{speeds}+edi*4-0x1c4]; mov [{state}],ebx;
    nextkey: inc edi; cmp edi,0x74; jb keys;
        mov eax,[{state}]; cmp eax,6; je count; cmp eax,10; je count;
    single: mov eax,1;
    count: mov [esp+32+20],eax; popad;
        lea ebp,[esi+0x36c]; jmp 0x43c59b
    """)
    hook(0x43c621,'lea ecx,[esi+0xb4]',"""
        dec dword ptr [esp+20]; jz done;
        cmp dword ptr [esi+0x1d8],0; jne done;
        mov ecx,esi; call 0x439b50;
        mov ecx,esi; call 0x43a9d0;
        lea ecx,[esi+0xb4]; call 0x414020;
        lea ebp,[esi+0x36c]; jmp 0x43c59b;
    done: add esp,24; lea ecx,[esi+0xb4]; jmp 0x43c627
    """)
    # Native idle readiness runs once per unit update. The enclosing loop
    # already applies the selected multiplier to the time between actions.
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
