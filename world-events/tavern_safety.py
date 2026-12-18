"""Keep the original inn and commission UI usable when a role is unavailable."""

SITES = {0x42ba66:5, 0x42bbf1:5, 0x42c18f:6, 0x42c1ad:24, 0x42c1fc:6,
         0x449379:6, 0x448b7f:6}


def emit(put, asm, here, patch, roster):
    hooks = {}

    def redirect(site, expected, body, opcode='jmp'):
        original = bytes.fromhex(expected)
        assert len(original) == SITES[site]
        dest = put(asm(body, here()))
        patch(site, original, asm(f'{opcode} {dest}', site) + b'\x90' * (len(original) - 5))
        hooks[hex(site)] = hex(dest)

    # The list sentinel lives from the inn constructor to the original destructor.
    # Its private tail holds an optional, unlinked representative and a dialog flag.
    # Neither the six seats nor the save format change.
    redirect(0x42ba66, 'e8e7490200', '''
        push 0x4f4
        call 0x450452
        add esp,4
        test eax,eax
        jz done
        mov dword ptr [eax+0x4f0],0
    done: ret
    ''', 'call')

    # A fully deployed Forum may have no idle character. Never borrow the
    # deployed leader's bankroll. The normal exit credits the temporary wallet.
    redirect(0x42bbf1, 'e85ad00000', '''
        cmp dword ptr [ecx+4],1
        jne native
        cmp dword ptr [ecx+0xa0],0
        je fallback
        cmp dword ptr [ecx+0x50a4c],0
        je fallback
        call 0x438c50
        test eax,eax
        jnz done
        mov ecx,[esi+0x50]
    fallback:
        push edi
        push esi
        mov edi,[esi+0xac]
        add edi,12
        mov edx,edi
        mov esi,[ecx+0xa0]
        mov ecx,0x139
        test esi,esi
        jz blank
        rep movsd dword ptr es:[edi],dword ptr [esi]
        jmp ready
    blank:
        xor eax,eax
        rep stosd
        mov dword ptr [edx],14
        mov dword ptr [edx+0x3c],1
    ready:
        pop esi
        pop edi
        mov eax,edx
    done: ret
    native: jmp 0x438c50
    ''', 'call')

    # Only 0 (bartender), 1 (waitress), 2 (dealer) and six seats are click targets.
    redirect(0x42c18f, '8b793083ff04', '''
        test ecx,ecx
        jz 0x42c4a3
        cmp dword ptr [esi+0x50],0
        je 0x42c4a3
        mov edi,[ecx+0x30]
        cmp edi,8
        ja 0x42c4a3
        test edi,edi
        jnz actor
        mov eax,[esi+0x50]
        cmp dword ptr [eax+4],1
        je dispatch
    actor:
        cmp dword ptr [esi+edi*4+0x7c],0
        je 0x42c4a3
    dispatch:
        cmp edi,4
        jmp 0x42c195
    ''')

    # 442a20 runs its own message loop. Suppress re-entry on this inn only.
    # Its normal portrait-free mode still allows the player to view orders.
    redirect(0x42c1ad, '8b567c8bce8b82a8000000506a046884d94600e85b680100', f'''
        mov ecx,[esi+0xac]
        test ecx,ecx
        jz 0x42c4a3
        cmp dword ptr [ecx+0x4f0],0
        jne 0x42c4a3
        mov dword ptr [ecx+0x4f0],1
        push esi
        call {roster}
        test eax,eax
        jz orders
        mov ecx,[esi+0xac]
        test ecx,ecx
        jz 0x42c4a3
        mov dword ptr [ecx+0x4f0],0
        jmp 0x42c4a3
        orders:
        mov eax,[esi+0x7c]
        test eax,eax
        jz prompt
        mov eax,[eax+0xa8]
    prompt:
        push eax
        push 4
        push 0x46d984
        mov ecx,esi
        call 0x442a20
        mov ecx,[esi+0xac]
        test ecx,ecx
        jz 0x42c4a3
        mov dword ptr [ecx+0x4f0],0
        mov ecx,[0x48d394]
        test ecx,ecx
        jz 0x42c4a3
        cmp dword ptr [ecx+4],0
        je 0x42c4a3
        cmp dword ptr [0x48cc1c],0
        je 0x42c4a3
        jmp 0x42c1c5
    ''')
    redirect(0x42c1fc, '8b0d1ccc4800', '''
        test eax,eax
        jz 0x42c4a3
        mov ecx,[0x48cc1c]
        jmp 0x42c202
    ''')

    # The native formatter reads two towns, the issuing lord and sparse
    # faction tables. Use short display-only labels for unresolved records.
    labels = [put(t.encode('cp949')+b'\0') for t in
              ('의뢰 정보를 확인할 수 없습니다.', '의뢰인 미상', '목적지 미상')]
    fallback = ''
    for off, ptr in zip((0x1c,0x24,0x30),labels):
        fallback += f'''
            mov edi,[esp+{off}]
            test edi,edi
            jz next{off}
            mov esi,{ptr}
        copy{off}:
            lodsb
            stosb
            test al,al
            jnz copy{off}
        next{off}:
        '''
    redirect(0x449379, '8b95a0000000', f'''
        test ebp,ebp
        jz unavailable
        test eax,eax
        jz unavailable
        mov edx,[ebp+0xa0]
        test edx,edx
        jz unavailable
        cmp dword ptr [ebx+4],1
        ja unavailable
        mov ecx,[ebx+8]
        cmp ecx,21
        ja unavailable
        cmp dword ptr [ebx+4],1
        je status
        cmp dword ptr [ebx+0x14],21
        ja unavailable
    status:
        cmp dword ptr [ebx],2
        jne ok
        cmp dword ptr [ecx*4+0x463660],0
        je unavailable
    ok: jmp 0x44937f
    unavailable:
        {fallback}
        jmp 0x4495bd
    ''')
    redirect(0x448b7f, '8b80a0000000', '''
        mov eax,[eax+0xa0]
        test eax,eax
        jnz 0x448b85
        push edi
        jmp 0x448ba8
    ''')
    return hooks
