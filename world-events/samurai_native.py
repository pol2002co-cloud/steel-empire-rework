"""Native class 14. Character 14 remains the protagonist; row 278 is the
non-recruitable, ordinary samurai template. Existing 13 classes keep their
own class indices, picture offsets and economics.
"""
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parent
LIMITS=(0x40b4f5,0x40bad9,0x40be50,0x414fa7,0x414fd0,0x415041,0x4150f5)
SITES={**{p:3 for p in LIMITS},0x414b88:4,0x414b91:4,0x414da4:4,
       0x415054:4,0x415109:4,0x414faf:4,0x421182:4,0x414d5e:5,
       0x414d7d:7,0x415e00:6,0x439c7e:5,0x439d0c:5,0x415a77:7}
BASE_ID=278
def emit(put,asm,here,patch,original,offset):
    def u32(n):return struct.pack('<I',n)
    def words(n,*v):return struct.pack('<%dI'%n,*v)
    def block(va,n):
        i=offset(va)
        return original[i:i+n]
    def reloc(addr,old,new):patch(addr,u32(old),u32(new))
    name=put("사무라이".encode("cp949")+b'\0')
    names=put(block(0x46b4a8,14*4)+u32(name)+u32(0))
    # Preserve former per-level rolls, threshold, pay, and walking speed.
    growth=put(bytes(24)+block(0x460c98,13*24)+words(6,2,3,3,3,3,100))
    pay=put(block(0x460dd0,14*4)+u32(130))
    speed=put(block(0x461a28,14*4)+u32(14))
    for va in LIMITS:patch(va,b'\x83\xf8\x0d',b'\x83\xf8\x0e')
    for va in (0x414b88,0x414b91):reloc(va,0x46b4ac,names+4)
    for va in (0x415054,0x415109):reloc(va,0x460c80,growth)
    reloc(0x414da4,0x460c94,growth+20)
    reloc(0x414faf,0x460dd0,pay)
    reloc(0x421182,0x461a28,speed)
    def hook(site,src,body):
        old=asm(src,site)
        assert len(old)==SITES[site],(hex(site),old)
        stub=put(asm(body,here()))
        patch(site,old,asm(f'jmp {stub}',site)+b'\x90'*(len(old)-5))
    # Original figures consist of two banks of 13. Append two extra frames.
    for site,adjust,frame in ((0x414d5e,'dec eax',26),(0x414d7d,'add eax,12',27)):
        fetch='mov eax,[edx+ebp+0x38]'
        end=site+SITES[site]
        hook(site,f'{fetch};{adjust}',f'{fetch};cmp eax,14;jne stock;mov eax,{frame};jmp {end};stock:{adjust};jmp {end}')
    # Only redirect lookup of a CLASS during load, never the initial person lookup.
    hook(0x415e00,'push edx;call 0x415370',f'cmp edx,14;jne ready;mov edx,{BASE_ID};ready:push edx;call 0x415370;jmp 0x415e06')
    for site,target in ((0x439c7e,0x439c88),(0x439d0c,0x439d16)):
        hook(site,f'cmp ecx,5;je {target}',f'cmp ecx,14;je {target};cmp ecx,5;je {target};jmp {site+5}')
    # Only a sword can occupy a samurai's main slot. An unmodified ordinary
    # class cannot equip it even if a modded item's mask includes other jobs.
    hook(0x415a77,'mov eax,[esp+4];mov edx,[ecx+0x2c]',"""
        mov edx,[esp+4];cmp dword ptr [esp+8],0;jne orig;
        cmp dword ptr [edx+0x38],14;je sword;
        cmp dword ptr [ecx],83;je bad;jmp orig;
        sword:cmp dword ptr [ecx],83;jne bad;
        orig:mov eax,edx;mov edx,[ecx+0x2c];jmp 0x415a7e;
        bad:mov eax,2;ret
    """)
    return dict(names=names,growth=growth,speed=speed,pay=pay,template=BASE_ID)

def expand(char,portraits):
    from kage import pose
    from prepare_boss_facing_art import rle
    from PIL import Image,ImageOps
    def append(bank,more):
        n,=struct.unpack_from('<I',bank,4)
        assert bank[:4]==b'_RLE'
        offsets=[o+4*len(more) for o in struct.unpack_from(f'<{n}I',bank,8)]
        body=bytearray(bank[8+4*n:])
        for sprite in more:
            offsets.append((n+len(more))*4+len(body));body+=rle(sprite)
        return b'_RLE'+struct.pack('<I',len(offsets))+struct.pack(f'<{len(offsets)}I',*offsets)+body
    def label(row,at,value):
        row[at:at+32]=value.encode('cp949').ljust(32,b'\0')
    assert len(char)==4+277*348
    # Both Kagemaru and the generic template have a real class string.
    last=4+276*348
    label(char,last+72,'사무라이');struct.pack_into('<I',char,last+104,0)
    row=bytearray(char[4+4*348:4+5*348])
    struct.pack_into('<II',row,0,0,0)
    label(row,8,'사무라이');label(row,72,'사무라이')
    struct.pack_into('<I',row,104,0)
    struct.pack_into('<7I',row,144,1,80,40,60,60,80,30)
    char.extend(row);struct.pack_into('<I',char,0,BASE_ID)
    # The two status figures use the same authored design as the battle unit.
    figures=(ROOT/'extracted/Data.pak/figure.spr').read_bytes()
    assert struct.unpack_from('<I',figures,4)==(26,)
    def icon(n):
        art=pose(n);art=art.crop(art.getbbox());art.thumbnail((46,46),Image.Resampling.NEAREST)
        dst=Image.new('RGBA',(48,48));dst.alpha_composite(art,((48-art.width)//2,47-art.height));return dst
    face=Image.new('RGBA',(68,72),(26,27,44,255))
    sprite=pose(0);sprite=sprite.crop(sprite.getbbox())
    scaled=ImageOps.contain(sprite,(66,68),method=Image.Resampling.NEAREST)
    face.alpha_composite(scaled,((68-scaled.width)//2,70-scaled.height))
    return append(portraits,[face]),append(figures,[icon(0),icon(1)])
