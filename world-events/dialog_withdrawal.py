"""Native 640x480 dialog geometry and explicit town defense withdrawal."""
SITES={0x41b364:5,0x411252:6,0x41b46d:6,0x4210f0:8,0x43c7b9:6,0x439962:9}

def emit(put,asm,here,patch,pin):
    def code(source):
        return put(asm(source,here()))
    def hook(site,old,body):
        raw=bytes.fromhex(old)
        assert len(raw)==SITES[site]
        ptr=code(body)
        patch(site,raw,asm(f'jmp {ptr}',site)+b'\x90'*(len(raw)-5))
        return ptr
    # All six native size / control calculations use this converter. Top-level
    # origins are already in canvas pixels. The character card is fixed artwork.
    base=code("mov eax,0x00100008; ret")
    patch(0x411252,bytes.fromhex("8b3d98014600"),asm(f"mov edi,{base}; nop",0x411252))

    # A private call boundary identifies explicit withdrawal on the stack.
    # Keep native arrival and quest creation. Only its 'send invader home'
    # fallback for an existing siege is replaced. No global flag can leak.
    withdraw=code("""
        push dword ptr [esp+8]; push dword ptr [esp+8];
        call 0x421050; ret 8
    """)
    resume=withdraw+13
    # 421050 reserves 8 bytes and pushes ebx,ebp,esi,edi.
    hook(0x4210f0,"33c08d973c020000",f"""
        cmp dword ptr [esp+24],{resume}; jne stock;
        cmp [esi],edi; jne stock;
        cmp dword ptr [esi+4],2; jb stock; cmp dword ptr [esi+4],62; ja stock;
        mov eax,[ebx+0x808]; test eax,eax; jz stock;
        cmp dword ptr [eax],12; jb stock; cmp dword ptr [eax],20; ja stock;
        cmp dword ptr [eax+0x18],3; jae stock;
        mov ecx,[eax+0x14]; dec ecx; cmp ecx,14; ja stock;
        cmp [eax+0x10],ebx; jne stock;
        mov edx,[esi+ecx*4+0x50654]; test edx,edx; jz check;
        cmp dword ptr [edx],1; jne stock;
      check:
        xor ecx,ecx;
      scan:
        mov edx,[esi+ecx*4+0x50654]; test edx,edx; jz next;
        cmp dword ptr [edx],1; jne next;
        cmp [edx+8],esi; je 0x4210ae;
      next:
        inc ecx; cmp ecx,15; jb scan;
      stock:
        xor eax,eax; lea edx,[edi+0x23c]; jmp 0x4210f8
    """)
    # The attacker already incremented the defender slot. Its old target
    # 41b471 is now inside the defense hook, so go directly to battle.
    patch(0x41b364,asm("jmp 0x41b471",0x41b364),asm("jmp 0x41b484",0x41b364))
    # Dialog 195, control 1111 is the explicit retreat button (result 0).
    # Other arrivals also enter 41b475, so branch *before* that shared path.
    hook(0x41b46d,"8b5c241085ed",f"""
        mov ebx,[esp+0x10]; test ebp,ebp; jnz 0x41b484;
        mov ecx,[esi+0x50]; push ebx; push edi; call {withdraw};
        jmp 0x41b61f
    """)

    # Support an explicit order during the planning phase too. Verify the
    # defending army's real berth and the invader's live world actor. Reject
    # private formations, scripted encounters and field/attacking battles.
    context=code("""
        push ebx; push esi; push edi;
        cmp dword ptr [ecx+0x1e8],1; jne no;
        mov esi,[ecx+0x48]; test esi,esi; jz no;
        cmp dword ptr [esi+4],2; jb no; cmp dword ptr [esi+4],62; ja no;
        mov edi,[esi]; test edi,edi; jz no; cmp edi,[0x48c3d8]; jne no;
        mov ebx,[ecx+0x4c]; test ebx,ebx; jz no;
        cmp dword ptr [ebx],1; jne no; cmp [ebx+8],esi; jne no;
        mov eax,[ebx+0x14]; dec eax; cmp eax,8; ja no;
        cmp [esi+eax*4+0x50654],ebx; jne no;
        mov ebx,[ecx+0x50]; test ebx,ebx; jz no;
        cmp dword ptr [ebx],12; jb no; cmp dword ptr [ebx],20; ja no;
        cmp dword ptr [ebx+8],0; jne no;
        mov eax,[ebx+0x14]; dec eax; cmp eax,14; ja no;
        mov eax,[ebx+0x10]; test eax,eax; jz no; cmp [eax+0x808],ebx; jne no;
        xor ebx,ebx;
      find:
        mov edx,[edi+ebx*4+0x23c]; test edx,edx; jz next;
        cmp [edx+0x7c],esi; je done;
      next:
        inc ebx; cmp ebx,100; jb find;
      no: xor eax,eax;
      done: pop edi; pop esi; pop ebx; ret
    """)
    question=put('주둔군 전체를 철수하고 적에게 도시를 넘기시겠습니까?'.encode('cp949')+b'\0')
    # The deadline word is zero until enemy commander death. Reserve a
    # distinct value only for the interval from confirmation to scene close.
    mark=0x57445257
    hook(0x43c7b9,"39aed4010000",f"""
        pushfd; pushad;
        cmp dword ptr [esi+0x1d8],0; jne resume;
        cmp dword ptr [esi+0xe48],0; jne resume;
        cmp dword ptr [0x4880e0],0; jne resume;
        push 0x11; call dword ptr [0x460194]; test ax,0x8000; jz resume;
        mov ecx,[0x487f3c]; test ecx,ecx; jz resume;
        push 1; push 0x52; call 0x406390; test eax,eax; jz resume;
        mov ecx,esi; call {context}; test eax,eax; jz resume;
        mov eax,[esi+0x200]; cmp dword ptr [eax+0x138],0; je resume;
        mov eax,[esi+0x204]; cmp dword ptr [eax+0x138],0; je resume;
        push 0; push 4; push {question}; mov ecx,esi; call 0x442a20;
        cmp eax,6; jne resume;
        mov dword ptr [esi+0xe48],{mark};
        mov ecx,[0x48cc1c]; call 0x443c50;
        popad; popfd; jmp 0x43c9c3;
      resume:
        popad; popfd; cmp [esi+0x1d4],ebp; jmp 0x43c7bf
    """)
    hook(0x439962,"8b4d3851e87b670100",f"""
        cmp dword ptr [ebp+0xe48],{mark}; jne resume;
        mov dword ptr [ebp+0xe48],0;
        cmp dword ptr [0x48d39c],1; jne resume;
        pushad; mov ecx,ebp; call {context}; test eax,eax; jz done;
        push edx; push eax; mov ecx,[0x48c3d8]; call {withdraw};
      done: popad;
      resume: pushad;push 0;push ebp;call {pin};popad; mov ecx,[ebp+0x38]; push ecx; call 0x4500e6; jmp 0x43996b
    """)
    return dict(canvas=[640,480],base_units=[8,16],withdraw=hex(withdraw),context=hex(context),marker=mark)
