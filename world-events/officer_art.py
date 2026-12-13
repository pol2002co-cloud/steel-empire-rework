"""Original officer portraits in the stock portrait library and event frame."""
from pathlib import Path
import struct
from PIL import Image, ImageOps
from prepare_boss_facing_art import rle

ROOT = Path(__file__).resolve().parent
NAMES = ("도안", "세라빈", "바르칸", "피오라", "로웬", "미레아", "오르탄",
         "엘비라", "에린", "토르벤", "루시카", "브란트", "비올라")
LEVELS = (15,18,21,24,27,30,33,36,39,42,45,48,51)
ACTIVE = (5,12,9,12,5,3,9,18,12,5,3,9,18)
PASSIVE = (9,10,65,130,5,68,65,132,10,33,36,192,24)

GUESTS = ("카일","레오나","발터","셀레네","아델하이트","이사벨","하야토","지그프리트")
GUEST_JOBS = (2,3,10,9,7,13,5,4)

def portraits():
    with Image.open(ROOT / "officer_portraits.png") as source:
        atlas = source.convert("RGB")
    for i in range(len(NAMES)):
        x, y = i % 4, i // 4
        yield atlas.crop((x*atlas.width//4+2,y*atlas.height//4+2,
                          (x+1)*atlas.width//4-2,(y+1)*atlas.height//4-2))

def extend_tables(char):
    count, = struct.unpack_from("<I",char)
    assert count == 255 and len(char) == 4+348*count
    spr = (ROOT/"extracted/Data.pak/portrait.spr").read_bytes()
    assert spr[:8] == b"_RLE"+struct.pack("<I",count)
    offsets = list(struct.unpack_from(f"<{count}I",spr,8))
    frames = bytearray(spr[8+count*4:])
    offsets = [v+(len(NAMES)+len(GUESTS)+1)*4 for v in offsets]
    for i, face in enumerate(portraits()):
        job = i+1
        row = bytearray(char[4+348*i:4+348*job])
        struct.pack_into("<2I",row,0,0,0)  # dormant template, never a normal recruit
        row[8:40] = NAMES[i].encode("cp949").ljust(32,b"\0")
        row[40:72] = ("여" if i in (1,3,5,7,8,10,12) else "남").encode("cp949").ljust(32,b"\0")
        level=LEVELS[i]
        struct.pack_into("<11I",row,144,level,180+4*level,40+level,90+level,
                         75+level,110+level,60+level,18,18,ACTIVE[i],PASSIVE[i])
        char.extend(row)
        offsets.append((count+len(NAMES)+len(GUESTS)+1)*4+len(frames))
        frames.extend(rle(ImageOps.fit(face,(68,72)).convert("RGBA")))
    from frontier_assets import cell
    for i, (name, job) in enumerate(zip(GUESTS, GUEST_JOBS)):
        start = 4 + 348 * (count + job - 1)
        row = bytearray(char[start:start+348])
        row[8:40] = name.encode("cp949").ljust(32,b"\0")
        row[40:72] = ("여" if i in (1,3,4,5) else "남").encode("cp949").ljust(32,b"\0")
        level = 20 + i * 10
        struct.pack_into("<11I",row,144,level,230+level*5,55+level,125+level*2,
                         105+level*2,135+level*2,85+level,25+i*10,20+i*10,
                         (12,9,5,12,3,18,9,5)[i],(10,65,33,130,68,24,5,129)[i])
        char.extend(row)
        base = 4*(count+len(NAMES)+len(GUESTS)+1)
        offsets.append(base+len(frames))
        frames.extend(rle(ImageOps.fit(cell(i),(68,72)).convert("RGBA")))
    start=4+348*(count+4)
    row=bytearray(char[start:start+348])
    row[8:40]="카게마루".encode("cp949").ljust(32,bytes(1))
    struct.pack_into("<11I",row,144,65,320,20,220,210,130,130,55,40,12,10)
    char.extend(row)
    offsets.append(base+len(frames))
    frames.extend(rle(ImageOps.fit(cell(0,"east_atlas.png"),(68,72)).convert("RGBA")))
    struct.pack_into("<I",char,0,len(offsets))
    return b"_RLE"+struct.pack("<I",len(offsets))+struct.pack(f"<{len(offsets)}I",*offsets)+frames

