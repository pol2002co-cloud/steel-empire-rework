"""Select independent combat sprites for the four forged variants."""
import struct
from functools import lru_cache

from archive import ROOT
from legend_machines import MODELS

ART = ROOT / 'legend-combat-art'
CHASSIS = ('tkk', 'tkh', 'pkb', 'pkh')


from frontier_assets import BOSSES, cell
VARIANTS = [(m,c,"") for m,c in zip(MODELS,CHASSIS)]
VARIANTS.append((dict(name="일식의 파수기",base_id=16),"tkk","eclipse-"))
VARIANTS.extend((dict(name=n,base_id=k),c,f"raid{i}-") for i,(n,k,c) in enumerate(BOSSES))
RAID_FRAMES = {
    f'{prefix}{chassis}{facing}{action}.nr2': (index, facing, action)
    for index, (_, chassis, prefix) in enumerate(VARIANTS[len(MODELS):])
    for facing in 'fb' for action in ('std', 'sht')
}


def raid_pose(index, facing, action, bounds, *, exact=False):
    """Sample each pose directly from its large atlas, before palette conversion."""
    from PIL import Image, ImageChops, ImageFilter, ImageOps
    if index:
        image = cell((8 if action == 'std' else 12) + index - 1)
        if exact:
            # The atlas shadow has a darker magenta fringe visible at 3x.
            r, g, b, a = image.split()
            fringe = ImageChops.subtract(ImageChops.darker(r, b), g)
            image.putalpha(ImageChops.subtract(a, fringe.point(lambda n: 255 if n > 30 else 0)))
    else:
        with Image.open(ROOT/'eclipse_raid.png') as sheet:
            x = 0 if action == 'std' else 2*sheet.width//3
            image = sheet.crop((x, 0, x+sheet.width//3, sheet.height))
        image = image.crop(image.getchannel('A').point(lambda v: 255 if v >= 128 else 0).getbbox())
    if facing == 'f':
        image = ImageOps.mirror(image)
    if exact:
        image = image.resize(bounds, Image.Resampling.LANCZOS)
    else:
        image.thumbnail(bounds, Image.Resampling.LANCZOS, reducing_gap=None)
    ink = image.convert('RGB').filter(ImageFilter.UnsharpMask(1, 55 if exact else 105, 5))
    ink.putalpha(image.getchannel('A'))
    return ink


@lru_cache(maxsize=None)
def combat_sprite(filename):
    from unit_remaster import remaster
    data = (ART / filename).read_bytes()
    if filename in RAID_FRAMES:
        from prepare_legend_combat_art import build_animation
        index, facing, action = RAID_FRAMES[filename]
        # Keep the chassis' ground point, recoil and event frames. The front
        # and back views now have matching silhouettes at the same scale.
        image = raid_pose(index, facing, action, (136, (104, 78, 70, 106)[index]))
        muzzle = (image.width*(.96 if facing=='f' else .04),
                  image.height*(.17,.48,.94,.35)[index])
        data, _ = build_animation(data, image, muzzle, fitted=True)
    return remaster(filename.split('-')[-1], data)


def put_pair(put, idle, shot):
    # Forged machines often have identical one-image banks. Keep both
    # animation headers, with the first relative frame offset sharing the art.
    a, b = idle.index(b'_RLE'), shot.index(b'_RLE')
    if idle[a:] == shot[b:] and struct.unpack_from('<I', idle, a+4)[0] == 1:
        header = idle[:a+8] + struct.pack('<I', 4+b+12)
        start = put(header + shot)
        return start, start + len(header)
    return put(idle), put(shot)


def emit(put, asm, address):
    """Return a native selector, called only for ordinary-style battle actors."""
    cases = []
    assets = {}
    for index, (model, chassis, prefix) in enumerate(VARIANTS):
        locations = []
        for direction in 'fb':
            names = [f'{prefix}{chassis}{direction}{action}.nr2' for action in ('std', 'sht')]
            pair = put_pair(put, *(combat_sprite(name) for name in names))
            locations.extend(pair)
            assets.update(zip(names, map(hex, pair)))
        table = put(struct.pack('<4I', *locations))
        checks = [
            f"cmp dword ptr [edx+4],{model['base_id']}; jne next_{index};",
            *[
                f"cmp byte ptr [edx+{12 + i}],{value}; jne next_{index};"
                for i, value in enumerate(model['name'].encode('cp949') + b'\0')
            ],
        ]
        cases.extend(checks)
        cases.append(f'''
          mov ecx,[esp+4]; mov eax,[ecx]; or eax,0x20202020;
          cmp eax,{int.from_bytes((chassis+'f').encode(), 'little')}; je front_{index};
          cmp eax,{int.from_bytes((chassis+'b').encode(), 'little')}; jne missing;
          mov eax,2; jmp action_{index};
        front_{index}: xor eax,eax;
        action_{index}: movzx ecx,byte ptr [ecx+5]; or cl,32;
          cmp cl,0x74; je selected_{index};
          cmp cl,0x68; jne missing; inc eax;
        selected_{index}: mov eax,[eax*4+{table}]; ret 4;
        next_{index}:
        ''')
    selector = put(asm(f'''
      mov edx,[edx+0x15c]; test edx,edx; jz missing;
      {" ".join(cases)}
    missing: xor eax,eax; ret 4;
    ''', address()))
    return selector, dict(selector=hex(selector), assets=assets)
