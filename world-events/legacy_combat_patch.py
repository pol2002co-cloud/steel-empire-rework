"""Route stock impact notifications and completed player orders to legacy rules."""
import struct

def emit(put, asm, address, patch, exports):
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
