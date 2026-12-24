"""Field interface, verified title options and professional facility directors."""
import struct

VERSION="0.43.0"

def emit(put,asm,address,patch,exports):
    # The stock specialist formulas compare a scalar class ID to 0x800.
    # Restore their class gates while retaining the original level/aptitude formula.
    for site,job in ((0x4331c7,8),(0x433816,11),(0x43414d,11)):
        patch(site,asm('cmp dword ptr [eax+0x38],0x800',site),
              bytes.fromhex('817838')+struct.pack('<I',job))
    # Apply the launch preference only when the startup controller is created.
    version_label=('Ver. 1.03  /  Rework '+VERSION).encode('ascii')
    title_ptr=put(version_label+bytes(1))
    patch(0x44597b,struct.pack('<I',0x46f53c),struct.pack('<I',title_ptr))
    patch(0x445985,struct.pack('<I',0x21a),struct.pack('<I',640-20-len(version_label)*6))
    quick_key=put(b'STEEL_REWORK_QUICK_START'+bytes(1))
    quick=put(asm(f"""
        push ecx; push edx; sub esp,4; mov eax,esp; push 4; push eax; push {quick_key};
        call dword ptr [0x460140]; cmp eax,1; jne normal;
        cmp byte ptr [esp],0x31; jne normal; mov eax,2; jmp state;
        normal: xor eax,eax;
        state: mov [esi+0x34],eax; add esp,4; pop edx; pop ecx; jmp 0x4447a1
    """,address()))
    patch(0x44479a,asm('mov dword ptr [esi+0x34],0',0x44479a),asm(f'jmp {quick}',0x44479a)+bytes([0x90])*2)
    repayment=int(exports['we_repayment'],16)
    repayment_hook=put(asm(f"""
        push esi; push edi; call {repayment}; test eax,eax; js manual;
        mov esi,eax; mov [esp+0x14],eax; jmp 0x43028f;
        manual: push 0x68; call 0x450452; jmp 0x430230
    """,address()))
    patch(0x430229,asm('push 0x68;call 0x450452',0x430229),asm(f'jmp {repayment_hook}',0x430229)+bytes([0x90])*2)
    # The amount widget is shared with other activities. Tag only this instance
    # with an equivalent vtable so other number pickers retain their stock input.
    amount_table=put(struct.pack('<7I',0x42cdd0,0x413340,0x442630,0x4017b0,0x411560,0x410a70,0x4114b0))
    tag=put(asm(f'mov dword ptr [eax],{amount_table}; mov [esp+0x10],eax; jmp 0x43025d',address()))
    patch(0x430253,bytes.fromhex('89442410eb04'),asm(f'jmp {tag}',0x430253)+bytes([0x90]))
    digit=int(exports['we_repayment_digit'],16)
    key=put(asm(f"""
        cmp dword ptr [edi],{amount_table}; jne stock;
        cmp dword ptr [esp+0x28],0x102; jne stock;
        pushad; push dword ptr [esp+0x4c]; push edi; call {digit};
        test eax,eax; popad; jnz handled;
        stock: cmp dword ptr [esp+0x28],0x12; jmp 0x411041;
        handled: jmp 0x4110cd
    """,address()))
    patch(0x41103c,bytes.fromhex('837c242812'),asm(f'jmp {key}',0x41103c))
    # Screens that share 0x4267d0 close only by clicking the EXIT border.
    # Esc now does the same; reading it as an edge keeps one press to one screen.
    leave=put(asm("""
        cmp esi,1; pop esi; je key; test byte ptr [esp+0x28],2; jne close;
        key: mov ecx,[0x487f3c]; push 1; push 0x1b; call 0x406390; test eax,eax; je 0x426860;
        close: jmp 0x426855
    """,address()))
    patch(0x426848,asm('cmp esi,1;pop esi;je 0x426860',0x426848),asm(f'jmp {leave}',0x426848)+bytes([0x90]))
    # A finished speech page accepted click, Enter and Space only.
    page=put(asm("""
        push 0x20; call 0x406370; test eax,eax; jne 0x412c96;
        mov ecx,[0x487f3c]; push 1; push 0x1b; call 0x406390; test eax,eax; jne 0x412c96;
        jmp 0x412dfd
    """,address()))
    patch(0x412c87,asm('push 0x20;call 0x406370;test eax,eax;je 0x412dfd',0x412c87),asm(f'jmp {page}',0x412c87)+bytes([0x90])*10)
    # FONTS/127 (6x12) stored the comma as an exact period: 90,000 read as 90.
    comma=0x48f7c0+8+12*ord(',')
    patch(comma,bytes(8)+bytes([0x10,0x10,0,0]),bytes(8)+bytes([0x10,0x10,0x20,0]))
    return quick
