"""Keep the original inn and commission UI usable when a role is unavailable."""

SITES = {0x42ba66:5, 0x42bbf1:5, 0x42c18f:6, 0x42c1ad:24, 0x42c1fc:6,
         0x449379:6, 0x448b7f:6,
         0x448215:6, 0x41b538:6, 0x4480f8:7, 0x448184:7, 0x448072:6,
         0x4494d1:5, 0x449548:7, 0x4495a4:6}


def emit(put, asm, here, patch, roster, lord):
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
    # Scripts retain the founding country at +8. Dialogue must follow the
    # current speaker, using the same owner as the town summary.
    def friendly(town):
        return f'''
            cmp dword ptr [{town}+4],1
            jbe stock
            pushad
            push 2
            push {town}
            call {lord}
            cmp eax,1
            popad
            jne stock
        '''

    def line(text):
        return put((text+'@w').encode('cp949')+b'\0')

    # This branch is reached only after searching the live commission list.
    redirect(0x448215, '8b8ef4090500', f'''
        {friendly('esi')}
        mov eax,{line('아군이 확보한 #i%s#n 본거지입니다.@n총독부에서 주둔군과 함께 성문을 지키고 있습니다.')}
        cmp dword ptr [esi+4],63
        jae report
        mov eax,{line('아군이 #i%s#n 수도를 장악했습니다.@n통치를 유지하려면 전투 군단을 남겨 주십시오.')}
        test byte ptr [esi+0x10],2
        jnz report
        mov eax,{line('아군 관할 도시 #i%s#n에서 보고드립니다.@n현재 접수된 의뢰가 없습니다.')}
    report:
        add esi,0x14
        push esi
        mov ecx,[esp+0x4f4]
        jmp 0x448289
    stock:
        mov ecx,[esi+0x509f4]
        jmp 0x44821b
    ''')
    # A rival field army can still counterattack after losing its home.
    # Retain the warning and response, but do not have our governor threaten Forum.
    redirect(0x41b538, '8b88a0000000', f'''
        {friendly('eax')}
        jmp 0x41b558
    stock:
        mov ecx,[eax+0xa0]
        test ecx,ecx
        jz 0x41b558
        jmp 0x41b53e
    ''')
    # Match the original argument order in both the audience and the journal.
    # Only replace format strings. Acceptance, seasonal pay and cleanup stay native.
    offer=line('#w%s#n에 빼앗긴 #i%s#n 탈환을 요청합니다.@n아군 작전 보상은 #g%d#n겔더입니다.')
    win=line('아군이 #i%s#n에서 #w%s#n 부대를 몰아냈습니다.@n탈환 보상 #g%d#n겔더를 지급합니다.')
    request=line('아군의 도시 탈환 작전이 진행 중입니다.@n목표 도시와 보상은 의뢰 목록에서 확인하십시오.')
    invaded=line('#s%s#n 방면의 #i%s#n에 #w%s#n 부대가 진입했습니다.@n아군은 도시 탈환을 준비하고 있습니다.')
    captured=line('#s%s#n 방면에서 아군이 #i%s#n 점령에 성공했습니다.')
    for site,original,town,reg,load,message in (
        (0x4480f8,'8b049508364600','esi','eax','mov eax,[edx*4+0x463608]',request),
        (0x448184,'8b0c8560364600','esi','ecx','mov ecx,[eax*4+0x463660]',offer),
        (0x448072,'8b15c0364600','esi','edx','mov edx,[0x4636c0]',win),
        (0x4494d1,'a1b8364600','ebp','eax','mov eax,[0x4636b8]',invaded),
        (0x449548,'8b0c8560364600','ebp','ecx','mov ecx,[eax*4+0x463660]',offer),
        (0x4495a4,'8b0dc0364600','eax','ecx','mov ecx,[0x4636c0]',win),
    ):
        resume=site+SITES[site]
        guard=''
        if site==0x4480f8:
            guard='cmp dword ptr [edi+4],0; jne stock'
        if site==0x4494d1:
            guard=f'cmp dword ptr [ebx+0x14],1; jne check; mov eax,{captured}; jmp {resume}; check:'
        redirect(site,original,f'''
            {guard}
            {friendly(town)}
            mov {reg},{message}
            jmp {resume}
        stock:
            {load}
            jmp {resume}
        ''')
    return hooks
