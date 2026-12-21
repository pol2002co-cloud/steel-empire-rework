"""Route stock impact notifications and completed player orders to legacy rules."""
import struct

def emit(put, asm, address, patch, exports):
    # Preserve the stock hit, armor and death paths. The common hook sees
    # EAX only after defense and posture, before HP is subtracted. Two
    # handlers branch to the middle of an 8-byte span; consolidate both
    # incoming branches onto the span start and replay the clamp there.
    for site, before, resume in ((0x43e78e, "294654eb02", 0x43e795),
                                 (0x43fc00, "b801000000294654", 0x43fc08),
                                 (0x4414c5, "b801000000294654", 0x4414cd)):
        saved = bytes.fromhex(before)
        target = put(asm(f"""
            cmp eax,1; jge adjust; mov eax,1;
          adjust: push ecx; push edx; push eax; push esi;
            call {exports['we_lg_adjust']};
            pop edx; pop ecx; sub [esi+0x54],eax; jmp {resume}
        """, address()))
        patch(site, saved, asm(f"jmp {target}",site)+b"\x90"*(len(saved)-5))
    for site, offset in ((0x43fbfe,5),(0x441491,55),(0x4414c3,5)):
        patch(site, bytes((0x7d,offset)), b"\x90\x90")
    # Vehicle guns compare their reload counter as unsigned. Use a tagged
    # countdown for the extra wait before tick zero, leaving normal values
    # (including the native one- or two-tick random lead) unchanged.
    site = 0x43efd8
    delayed = put(asm("""
        mov edx,[esi+0x154]; cmp edx,0x80000001; jb resume;
        cmp edx,0x8000ffff; ja resume;
        dec edx; cmp edx,0x80000000; jne keep; xor edx,edx;
      keep: mov [esi+0x154],edx; jmp 0x43f035;
      resume: jmp 0x43efde
    """,address()))
    patch(site, bytes.fromhex("8b9654010000"), asm(f"jmp {delayed}",site)+b"\x90")
    # EDI holds the final percentage immediately before the native RNG.
    # The guaranteed-hit marker exists only on the private prestige packet.
    for site, packet in ((0x43e735,"ebx"), (0x43fb99,"ebx"),
                         (0x4413bd,"ebp"), (0x441437,"ebp")):
        roll = put(asm(f"""
            cmp dword ptr [{packet}+8],0x40000000; je guaranteed;
            cmp edi,15; jge upper; mov edi,15;
          upper:
            cmp edi,95; jle sample; mov edi,95; jmp sample;
          guaranteed:
            mov edi,100;
          sample:
            jmp 0x45046d
        """, address()))
        patch(site, asm("call 0x45046d", site), asm(f"call {roll}", site))
    # Other messages, including effects and animation, keep the original ABI.
    for slot, handler in ((0x463220,0x43e2f0),(0x46327c,0x43fa40),(0x4632ac,0x441180)):
        stub=put(asm(f"""
            cmp dword ptr [esp+4],2005; jne original;
            push {handler}; push dword ptr [esp+16]; push dword ptr [esp+16]; push ecx;
            call {exports['we_legacy_impact']}; ret 12;
          original: jmp {handler}
        """,address()))
        patch(slot,struct.pack("<I",handler),struct.pack("<I",stub))
    # The stock routine clobbers its input stack argument in its loops. Wrap
    # its call so the original skill and the board survive until completion.
    site=0x43be70
    old=asm("sub esp,0x38; push ebx; push ebp",site)
    stock=put(asm(f"sub esp,0x38; push ebx; push ebp; jmp {site+len(old)}",address()))
    hook=put(asm(f"""
        push ecx; push dword ptr [esp+8]; call {stock};
        pop ecx; push dword ptr [esp+4]; push ecx; call {exports['we_legacy_order']}; ret 4
    """,address()))
    patch(site,old,asm(f"jmp {hook}",site))


    # The character decoder restores equipment and ID-derived sprite pointers
    # before its success epilogue. That one path serves every town and legion.
    site=0x415f41
    old=bytes.fromhex("5e 5f 8b c3 5d")
    hook=put(asm(f"push ebx; call {exports['we_restore_job_portrait']}; pop esi; pop edi; mov eax,ebx; pop ebp; jmp {site+5}",address()))
    patch(site,old,asm(f"jmp {hook}",site))
