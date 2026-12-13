"""Concert-only skip input and faster dancer performance progression."""

from concert_stage import SITES as STAGE_SITES
PATCH_SITES = {**STAGE_SITES,0x44F245: 5, 0x44F486: 8, 0x44F939: 5}


def emit(put, asm, address, patch):
    def hook(site, old, source):
        target = put(asm(source, address()))
        expected = bytes.fromhex(old)
        patch(site, expected, asm(f'jmp {target}', site) + b'\x90' * (len(expected) - 5))
        return target

    # One original RNG roll is shared by the concert's dancers. Keep the real
    # per-character level-up routine, including its normal level-99 cap.
    experience = hook(0x44F245, 'f7f98bda43', '''
        idiv ecx;
        lea ebx,[edx*2+2];
        jmp 0x44f24a
    ''')

    # Native concert gross income is score * (3 + RNG % 10) * 10.
    # Double that gross amount before the original 200-per-performer fee.
    income = hook(0x44F939, 'd1e08d1489', '''
        shl eax,2;
        lea edx,[ecx+ecx*4];
        jmp 0x44f93e
    ''')

    # The stock controller-depth guard at 44f47c has already rejected nested
    # dialogs. Only choreography/reaction states accept skip input. State 8 is
    # the single native settlement, and state 16 closes and awards experience.
    skip = hook(0x44F486, '8d7e40bb07000000', '''
        pushfd; pushad;
        mov eax,[esi+0x5c]; cmp eax,16; jae done;
        cmp eax,8; je done;
        cmp dword ptr [0x487f3c],0; je done;
        mov ecx,[0x487f3c]; push 1; push 0x20; call 0x406390;
        test eax,eax; jnz finish;
        mov ecx,[0x487f3c]; push 1; push 0x1b; call 0x406390;
        test eax,eax; jz done;
    finish:
        mov dword ptr [esi+0x5c],8;
        mov dword ptr [esi+0x60],0;
    done:
        popad; popfd;
        mov edi,[esi+0x40]; mov ebx,10;
        jmp 0x44f48e
    ''')
    # Check each candidate at most once.  When the tavern's eligible guests
    # have all been recruited, use its normal end-of-reactions transition.
    audience=hook(0x44f7d7, '8d8c2428020000', """
        push ebp; push ebx; push esi; lea ebp,[esp+12]; mov ebx,254;
        call 0x45046d; xor edx,edx; mov ecx,254; div ecx; lea esi,[edx+1];
    candidate:
        lea eax,[ebp+0x228]; push eax; push esi;
        mov ecx,[0x4880e8]; call 0x415370; test eax,eax; jz advance;
        mov edx,[ebp+0x228]; xor ecx,ecx;
    unique:
        cmp edx,[ebp+ecx*4+0x18]; je advance;
        inc ecx; cmp ecx,7; jb unique;
        cmp dword ptr [edi+0x50a50],120; jg found;
        cmp dword ptr [ebp+0x230],2; jne advance;
        push edx; mov ecx,edi; call 0x436ee0; test eax,eax; jz found;
    advance:
        inc esi; cmp esi,254; jbe next; mov esi,1;
    next:
        dec ebx; jnz candidate; pop esi; pop ebx; pop ebp; jmp 0x44f8da;
    found:
        mov edx,[ebp+0x228]; pop esi; pop ebx; pop ebp; jmp 0x44f845
    """)
    return dict(tavern_upgrade=dict(
        skip=hex(skip), audience=hex(audience), experience=hex(experience), income=hex(income),
        skip_keys=['Esc', 'Space'],
        skip_rule='Concert choreography/reactions enter the original settlement once; settlement dialogs and completion ignore skip keys.',
        experience_rule='Each original dancer performance award 1..20 becomes 2..40; native level-up and level-99 cap.',
        income_rule='Native performance score * (3 + RNG % 10) * 20 minus 200 per performer; stock no-profit handling.'))
