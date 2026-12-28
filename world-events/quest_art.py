"""Display original artwork inside the stock ShowPicture frame above OpenSpeechBox."""
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT, SCENES = 218, 172, 129
RAW = WIDTH * HEIGHT
FRAME_BYTES = 53383  # Event.pak / 시작1.Spr, decompressed including the _RLE file header
HEADER = struct.pack("<4I", int.from_bytes(b"SQA2", "little"), WIDTH, HEIGHT, SCENES)
FOCUS_X = (.35, .51, .40, .75, .51, .47)


def import_atlas():
    from PIL import Image, ImageOps
    palette = Image.new("P", (1, 1))
    palette.putpalette((ROOT / "extracted/Data.pak/steel.pal").read_bytes()[:768])
    payload = bytearray(HEADER)
    def finish(panel):
        # Each atlas is already resized with Lanczos. A second sharpen and a
        # blue shadow tint exaggerate palette steps in skin and small buildings.
        return panel.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
    def add_panel(panel):
        payload.extend(finish(panel).tobytes())

    def add_grid(filename,rows,focus):
        with Image.open(ROOT / filename) as source:
            atlas=source.convert("RGB")
        for scene,centre in enumerate(focus):
            x,y=scene%2,scene//2
            box=(x*atlas.width//2+3,y*atlas.height//rows+3,
                 (x+1)*atlas.width//2-3,(y+1)*atlas.height//rows-3)
            add_panel(ImageOps.fit(atlas.crop(box),(WIDTH,HEIGHT),Image.Resampling.LANCZOS,
                                   centering=(centre,.5)))

    add_grid("quest_art_atlas.png",3,FOCUS_X)
    add_grid("legend_machine_atlas.png",2,(.5,)*4)
    add_grid("quest_milestone_atlas.png",3,(.5,)*6)
    from research_icons import research_cards
    for panel in research_cards((WIDTH, HEIGHT)):
        add_panel(panel)
    # Scene IDs are persisted by callers and include seven research cards at 16..22.
    add_grid("field_operations_atlas.png",3,(.5,)*6)
    with Image.open(ROOT / "boss_profiles_atlas.png") as atlas:
        if atlas.size!=(WIDTH,5*HEIGHT):
            raise ValueError("Boss profiles must contain five native-size vertical cards")
        atlas=atlas.convert("RGB")
    for i in range(5):
        add_panel(atlas.crop((0,i*HEIGHT,WIDTH,(i+1)*HEIGHT)))

    with Image.open(ROOT/"eclipse_raid.png") as source:
        cell=source.convert("RGBA").crop((0,0,source.width//3,source.height))
        panel=Image.new("RGB",(WIDTH,HEIGHT),"#302c2d")
        cell.thumbnail((WIDTH-8,HEIGHT-8),Image.Resampling.LANCZOS)
        panel.paste(cell,((WIDTH-cell.width)//2,(HEIGHT-cell.height)//2),cell)
        add_panel(panel)
    from officer_art import portraits
    for portrait in portraits():
        add_panel(ImageOps.fit(portrait,(WIDTH,HEIGHT),centering=(.5,.36)))
    from frontier_assets import panels
    for panel in panels():
        add_panel(panel)
    with Image.open(ROOT/"dominion_atlas.png") as src:
        w,h=src.size
        for i in range(12):
            x,y=i%4,i//4
            panel=src.crop((x*w//4+4,y*h//3+4,(x+1)*w//4-4,(y+1)*h//3-4))
            add_panel(ImageOps.fit(panel.convert("RGB"),(WIDTH,HEIGHT)))
    from field_sprites import field_cards
    for frame in field_cards(payload):
        payload.extend(frame)
    # Append the nine Forum illustrations. Existing quest IDs stay stable.
    from interface_skin import label, metal, brass
    from PIL import ImageDraw
    names = ("포룸", "지휘 본부", "작전 수첩", "연구소", "무역 센터", "공항", "막사", "정비와 생산", "관청")
    with Image.open(ROOT / "forum_atlas.png") as atlas:
        w,h = atlas.width // 3, atlas.height // 3
        for i,name in enumerate(names):
            x,y = i%3*w, i//3*h
            crop = atlas.crop((x+4,y+4,x+w-4,y+h-4)).convert("RGB")
            panel = ImageOps.fit(crop, (WIDTH,HEIGHT), Image.Resampling.LANCZOS)
            panel = finish(panel)
            draw = ImageDraw.Draw(panel)
            left = (WIDTH - 50 - len(name)*14)//2
            right = WIDTH-1-left
            metal(draw, (left,144,right,169),94,True)
            for cx in (left+10, right-10):
                brass(draw,cx,156)
            label(panel,109,156,name,14,209)
            payload.extend(panel.tobytes())
    assert len(payload) == 16 + SCENES * RAW
    (ROOT / "QuestScenes.sqa").write_bytes(payload)


def emit(put, asm, address, stock_speech, stock_select=None):
    def code(source):
        return put(asm(source, address()))

    filename = put(("QuestScenes.sqa" + "\0").encode("utf-16le"))
    kernel = put(b"kernel32.dll\0")
    path_api = put(b"GetModuleFileNameW\0")
    open_api = put(b"CreateFileW\0")
    picture_name = put("시작1.Spr".encode("cp949") + b"\0")
    # Stock ShowPicture loads a private copy of the framed sprite. The four
    # opaque runs on each row contain 63/63/63/61 pixels. Validate the complete
    # layout before writing only the inside rectangle, keeping the original trim.
    inset = code("""
        push ebp; push ebx; push esi; push edi;
        mov eax,[esp+20]; mov esi,[esp+24]; test esi,esi; jz invalid;
        test eax,eax; jz invalid; mov edx,[eax+0x30]; test edx,edx; jz invalid;
        mov ebp,[edx]; test ebp,ebp; jz invalid; cmp ebp,[edx+4]; jne invalid;
        cmp dword ptr [ebp],0x454c525f; jne invalid; cmp dword ptr [ebp+4],1; jne invalid;
        cmp dword ptr [ebp+8],4; jne invalid; add ebp,12; cmp [eax+0x2c],ebp; jne invalid;
        cmp dword ptr [ebp],250; jne invalid; cmp dword ptr [ebp+4],206; jne invalid;
        cmp dword ptr [ebp+8],250; jne invalid; cmp dword ptr [ebp+12],206; jne invalid;
        lea ebx,[ebp+16]; lea edx,[ebp+840]; mov eax,824; mov ecx,206;
      check_row:
        cmp [ebx],eax; jne invalid; cmp byte ptr [edx],0xbf; jne invalid;
        cmp byte ptr [edx+64],0xbf; jne invalid; cmp byte ptr [edx+128],0xbf; jne invalid;
        cmp byte ptr [edx+192],0xbd; jne invalid; dec ecx; jz last_row;
        cmp byte ptr [edx+254],0; jne invalid;
        add ebx,4; add edx,255; add eax,251; jmp check_row;
      last_row:
        cmp byte ptr [edx+254],1; jne invalid;
      copy_rows:
        lea edx,[ebp+840+17*255]; mov ebx,172; cld;
      copy_row:
        lea edi,[edx+17]; mov ecx,47; rep movsb; inc edi;
        mov ecx,63; rep movsb; inc edi; mov ecx,63; rep movsb; inc edi;
        mov ecx,45; rep movsb; add edx,255; dec ebx; jnz copy_row;
        mov eax,1; jmp finish;
      invalid:
        xor eax,eax;
      finish:
        pop edi; pop esi; pop ebx; pop ebp; ret 8;
    """)
    # Load relative to the executable, including Unicode game directories.
    # Locals: 1024 WCHAR path, header, count, handle, allocation, CreateFileW.
    load = code(f"""
        push ebp; mov ebp,esp; push ebx; push esi; push edi; sub esp,2080;
        mov esi,esp; mov dword ptr [esi+2072],0;
        cmp dword ptr [ebp+8],{SCENES}; jae fail;
        push {kernel}; call dword ptr [0x460060]; test eax,eax; jz fail; mov ebx,eax;
        push {open_api}; push ebx; call dword ptr [0x460100]; test eax,eax; jz fail;
        mov [esi+2076],eax; push {path_api}; push ebx; call dword ptr [0x460100];
        test eax,eax; jz fail; push 1024; push esi; push 0; call eax;
        test eax,eax; jz fail; cmp eax,1024; jae fail;
      slash:
        dec eax; js fail; cmp word ptr [esi+eax*2],92; jne slash;
        inc eax; cmp eax,{1024-len("QuestScenes.sqa")-1}; ja fail;
        lea edi,[esi+eax*2]; push esi; mov esi,{filename}; mov ecx,{len("QuestScenes.sqa")+1}; cld; rep movsw; pop esi;
        push 0; push 0x80; push 3; push 0; push 1; push 0x80000000; push esi;
        call dword ptr [esi+2076]; cmp eax,-1; je fail; mov [esi+2068],eax;
        lea edx,[esi+2064]; lea ecx,[esi+2048]; push 0; push edx; push 16; push ecx; push eax;
        call dword ptr [0x460090]; test eax,eax; jz close_file;
        cmp dword ptr [esi+2064],16; jne close_file;
        cmp dword ptr [esi+2048],{int.from_bytes(b"SQA2","little")}; jne close_file;
        cmp dword ptr [esi+2052],{WIDTH}; jne close_file; cmp dword ptr [esi+2056],{HEIGHT}; jne close_file;
        mov eax,[esi+2060]; cmp eax,{SCENES}; je valid_count;
        cmp eax,120; je valid_count; cmp eax,92; je valid_count; cmp eax,80; je valid_count; cmp eax,64; je valid_count; cmp eax,48; je valid_count; cmp eax,35; je valid_count; cmp eax,34; je valid_count; cmp eax,23; je valid_count; cmp eax,10; jne close_file;
      valid_count:
        cmp dword ptr [ebp+8],eax; jae close_file;
        mov ebx,[ebp+8]; imul ebx,{RAW}; add ebx,16;
        push 0; push 0; push ebx; push dword ptr [esi+2068]; call dword ptr [0x460114]; cmp eax,ebx; jne close_file;
        push {RAW}; call 0x450452; add esp,4; test eax,eax; jz close_file;
        mov [esi+2072],eax; lea ecx,[esi+2064];
        push 0; push ecx; push {RAW}; push eax; push dword ptr [esi+2068]; call dword ptr [0x460090];
        test eax,eax; jz bad_read; cmp dword ptr [esi+2064],{RAW}; jne bad_read;
        jmp close_file;
      bad_read:
        push dword ptr [esi+2072]; call 0x4500e6; add esp,4; mov dword ptr [esi+2072],0;
      close_file:
        push dword ptr [esi+2068]; call dword ptr [0x460040];
      fail:
        mov eax,[esi+2072]; add esp,2080; pop edi; pop esi; pop ebx; pop ebp; ret 4;
    """)
    # Missing resources are unsafe for the stock picture loader. Check the
    # original private decompressed length through the same archive resolver.
    def framed(action):
      # Milestone scenes 10..13 were cropped with the first rows of the next
      # illustration. Continue the inner trim over those seven lines.
      return code(f"""
        push ebp; mov ebp,esp; push ebx; push esi; push edi;
        push dword ptr [ebp+20]; call {load}; test eax,eax; jz plain; mov edi,eax;
        push 0; push {picture_name}; call 0x447c50; add esp,8; test eax,eax; jz free_plain;
        mov ebx,[eax+4]; push eax; call 0x447da0; add esp,4; cmp ebx,{FRAME_BYTES}; jne free_plain;
        sub esp,0x34; mov esi,esp; mov ecx,esi; call 0x412380;
        push 0; push {picture_name}; push dword ptr [ebp+8]; mov ecx,esi; call 0x412410;
        test eax,eax; jz abandon; push edi; push esi; call {inset}; test eax,eax; jz abandon;
        mov eax,[ebp+20]; sub eax,10; cmp eax,3; ja trimmed; push esi; push edi;
        mov eax,[esi+0x30]; mov eax,[eax]; lea edx,[eax+852+182*255+17]; mov ebx,7; cld;
      trim_row:
        mov edi,edx; lea esi,[edx+7*255]; mov ecx,221; rep movsb; add edx,255; dec ebx; jnz trim_row;
        pop edi; pop esi;
      trimmed:
        push edi; call 0x4500e6; add esp,4;
        push dword ptr [ebp+16]; push dword ptr [ebp+12]; push dword ptr [ebp+8]; call {action};
        push eax; mov ecx,esi; call 0x4123c0; pop eax; add esp,0x34; jmp done;
      abandon:
        mov ecx,esi; call 0x4123c0; add esp,0x34;
      free_plain:
        push edi; call 0x4500e6; add esp,4;
      plain:
        push dword ptr [ebp+16]; push dword ptr [ebp+12]; push dword ptr [ebp+8]; call {action};
      done:
        pop edi; pop esi; pop ebx; pop ebp; ret 16;
    """)
    speech=framed(stock_speech)
    selection=framed(stock_select) if stock_select else 0
    return dict(quest_art_select=hex(selection),quest_art_speech=hex(speech), quest_art_load=hex(load),
                quest_art_inset=hex(inset), quest_art_draw=hex(0x412550))


if __name__ == "__main__":
    import_atlas()

