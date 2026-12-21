"""Accelerate real battle ticks. F5 also issues learned orders at round start."""
SKIP = 256


def auto_round():
    # ESI = board. Only take over planning / menus, never an in-flight order,
    # effect drain or settlement. 0x43a9d0 consumes the menu-close flag.
    # Command mask and once-per-round flag are those used by 0x43abaa.
    # Call the skill's own completion handler, including the prestige wrapper,
    # without scheduling the blocking leader speech / wind-up animation.
    return """
        cmp dword ptr [esi+0x1d8],3; ja leave_round;
        cmp dword ptr [esi+0x1f4],0; jne leave_round;
        mov edi,[esi+0x200]; test edi,edi; jz leave_round;
        cmp dword ptr [edi+0x138],0; je leave_round;
        mov eax,[esi+0x4c]; test eax,eax; jz leave_round;
        cmp dword ptr [eax],1; jne leave_round;
        cmp dword ptr [eax+0x34],0; je leave_round;
        cmp dword ptr [esi+0x204],0; je leave_round;
        xor ebx,ebx;
        mov [esi+0x1d8],ebx; mov [esi+0x1d4],ebx;
        mov [esi+0xe38],ebx; mov [esi+0x220],ebx;
        mov dword ptr [esi+0x224],1;
        cmp [esi+0x1f0],ebx; jne execute;
        mov edx,[edi+0x3c]; and edx,31; jz execute;
        test dl,2; jz attack;
        mov ecx,81;
      wounded:
        mov eax,[esi+ecx*4+0x224]; test eax,eax; jz check_next;
        cmp dword ptr [eax+0x138],0; je check_next;
        mov ebx,[eax+0x58]; shr ebx,1;
        cmp [eax+0x54],ebx; jbe heal;
      check_next:
        loop wounded;
      attack:
        test dl,8; jz single_target;
        xor ebx,ebx; mov ecx,81;
      enemies:
        mov eax,[esi+ecx*4+0x368]; test eax,eax; jz next_enemy;
        cmp dword ptr [eax+0x138],0; je next_enemy;
        inc ebx; cmp ebx,2; jae roar;
      next_enemy:
        loop enemies;
      single_target:
        mov eax,2; test dl,4; jnz order;
        xor eax,eax; test dl,1; jnz order;
        mov eax,4; test dl,16; jnz order;
        test dl,8; jnz roar;
      heal:
        mov eax,1; jmp order;
      roar:
        mov eax,3;
      order:
        mov dword ptr [esi+0x1f0],1;
        push eax; mov ecx,esi; call 0x43be70;
      execute:
        mov eax,[esi]; push 0; push 0; push 0x7d4;
        mov ecx,esi; call [eax+0x10];
      leave_round:
    """


def emit(put,asm,address,patch,state,exports):
    def hook(site,original,body):
        code=put(asm(body,address()))
        old=asm(original,site)
        patch(site,old,asm(f'jmp {code}',site)+b'\x90'*(len(old)-5))

    import struct
    speeds=put(struct.pack('<4I',1,6,10,SKIP))
    # A new encounter must always wait for consent before issuing commands.
    hook(0x439456,"mov [esi+0xe30],ebp",f"""
        mov [esi+0xe30],ebp;
        cmp dword ptr [0x476fe8],0; je speed_reset;
        pushad; call {exports['we_lg_reset']}; popad;
      speed_reset:
        cmp dword ptr [{state}],{SKIP}; jne resume;
        mov dword ptr [{state}],1;
      resume: jmp 0x43945c
    """)
    # 0 is planning, 4 executes the orders and 6 drains outstanding effects.
    # The stock action and round clocks belong to the whole simulation tick.
    # Keep our two locals above the native scratch area, including on re-entry.
    patch(0x43c470,asm("sub esp,0x104",0x43c470),asm("sub esp,0x10c",0x43c470))
    for site in (0x43c9a2,0x43c9bc,0x43c9d2):
        patch(site,asm("add esp,0x104",site),asm("add esp,0x10c",site))
    hook(0x43c47c,"call 0x439b50",f"""
        pushad; mov edi,0x71;
      keys: push edi; call dword ptr [0x460194]; test ax,0x8000; jz nextkey;
        mov ebx,[{speeds}+edi*4-0x1c4]; mov [{state}],ebx; jmp selected;
      nextkey: inc edi; cmp edi,0x75; jb keys;
      selected:
        cmp dword ptr [esi+0x4c],0; je no_legacy;
        cmp dword ptr [0x4880e0],0; jne no_legacy;
        xor eax,eax; cmp dword ptr [{state}],{SKIP}; sete al;
        push eax; push esi; call {exports['we_lg_tick']};
      no_legacy:
        cmp dword ptr [{state}],{SKIP}; jne phase;
        cmp dword ptr [0x4880e0],0; jne single;
        {auto_round()}
      phase:
        mov edx,[esi+0x1d8]; mov [esp+32+0x118],edx;
        test edx,edx; jz speed; cmp edx,4; je speed; cmp edx,6; jne single;
      speed: mov eax,[{state}]; cmp eax,6; je count; cmp eax,10; je count;
        cmp eax,{SKIP}; je count;
      single: mov eax,1;
      count: mov [esp+32+0x114],eax; popad;
        mov ecx,esi; call 0x439b50; jmp 0x43c481
    """)
    hook(0x43c7a9,"call 0x413bf0",f"""
        dec dword ptr [esp+0x114]; jz done;
        mov eax,[esi+0x1d8]; cmp eax,[esp+0x118]; jne done;
        mov ecx,esi; call 0x439b50; jmp 0x43c481;
      done:
        cmp dword ptr [{state}],{SKIP}; jne ui;
        cmp dword ptr [esi+0x1d8],0; jne ui;
        mov dword ptr [esi+0x1d4],0;
      ui: mov ecx,esi; call 0x413bf0; jmp 0x43c7ae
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

    labels=[put(x+b'\0') for x in (b'x1',b'x6',b'x10',b'SKIP')]
    hook(0x43ccd0,'call 0x403a90',f"""
        pushad; mov edi,ecx; mov eax,[{state}]; mov edx,{labels[0]};
        cmp eax,{SKIP}; jne normal; mov edx,{labels[3]}; jmp draw;
    normal: cmp eax,6; jne four; mov edx,{labels[1]}; jmp draw;
    four: cmp eax,10; jne draw; mov edx,{labels[2]};
    draw: mov ebx,[edi+0x74]; mov dword ptr [edi+0x74],6;
        mov eax,[esi+0xc]; sub eax,32; cmp edx,{labels[3]}; jne position;
        sub eax,16;
    position: push edx; push 8; push eax;
        call 0x403bd0; mov [edi+0x74],ebx;
        cmp dword ptr [esi+0x4c],0; je no_badge;
        push edi; push esi; call {exports['we_lg_draw']};
      no_badge: popad; call 0x403a90; jmp 0x43ccd5
    """)
