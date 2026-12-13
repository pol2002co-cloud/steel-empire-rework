"""Select independent combat sprites for the four forged variants."""
import struct

from archive import ROOT
from legend_machines import MODELS

ART = ROOT / 'legend-combat-art'
CHASSIS = ('tkk', 'tkh', 'pkb', 'pkh')


from frontier_assets import BOSSES
VARIANTS = [(m,c,"") for m,c in zip(MODELS,CHASSIS)]
VARIANTS.append((dict(name="일식의 파수기",base_id=16),"tkk","eclipse-"))
VARIANTS.extend((dict(name=n,base_id=k),c,f"raid{i}-") for i,(n,k,c) in enumerate(BOSSES))

def emit(put, asm, address):
    """Return a native selector, called only for ordinary-style battle actors."""
    cases = []
    assets = {}
    for index, (model, chassis, prefix) in enumerate(VARIANTS):
        locations = []
        for direction in 'fb':
            for action in ('std', 'sht'):
                filename = f'{chassis}{direction}{action}.nr2'
                filename=prefix+filename
                locations.append(put((ART / filename).read_bytes()))
                assets[filename] = hex(locations[-1])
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
