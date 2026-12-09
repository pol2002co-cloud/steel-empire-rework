"""Exercise the native battle sprite binder, blitter and click mask."""
from test_boss_facing import (
    setup, call, r, w, ret, UNIT, MACHINE, BATTLE, DEST, BITS, STOP,
    UC_HOOK_CODE, UC_X86_REG_ESP, UC_X86_REG_EAX, surface, manifest,
)
from archive import SRC, decode, entries
from legend_combat_art import CHASSIS
from legend_machines import MODELS
import struct

assets = manifest['legend_combat_art']['assets']
part = UNIT + 0x3000
resource_base = 0x2400000
lookup_arg = UNIT + 0x5000
archive = (SRC / 'Machine.pak').read_bytes()
records = {name.lower(): (f, o, s) for name, f, o, s, _ in entries(archive)}
cases = 0

for model, chassis in zip((*MODELS, dict(name="일식의 파수기",base_id=16)), (*CHASSIS, "tkk")):
    u = setup()
    u.mem_map(resource_base, 0x40000)
    u.mem_map(0, 4096)
    w(u, UNIT, 0x463268)
    w(u, UNIT+0x15c, MACHINE)
    w(u, MACHINE+4, model['base_id'])
    u.mem_write(MACHINE+12, model['name'].encode('cp949')+b'\0')
    w(u, UNIT+0x20, 320)
    w(u, UNIT+0x24, 240)
    surface(u)
    cache = {}
    lookups = []

    def read_asset(u, pc, size, _):
        if pc != 0x446490:
            return
        sp = u.reg_read(UC_X86_REG_ESP)
        name = bytes(u.mem_read(r(u,sp+4), 32)).split(b'\0')[0].decode('ascii').lower()
        lookups.append(name)
        u.reg_write(UC_X86_REG_EAX, cache[name][0])
        ret(u, 8)

    u.hook_add(UC_HOOK_CODE, read_asset)
    for direction in 'fb':
        for i, action in enumerate(('std', 'sht')):
            name = f'{chassis}{direction}{action}.nr2'
            f, o, size = records[name]
            raw = bytes(decode(archive[o:o+size]) if f else archive[o:o+size])
            pointer = resource_base + (2*('fb'.index(direction))+i)*0x10000
            u.mem_write(pointer, raw)
            cache[name] = pointer, raw
            u.mem_write(lookup_arg+32*i, name.upper().encode()+b'\0')
            call(u, 0x413d80, ecx=part+(0x164 if i == 0 else 0x1c4))
        for legendary in (True, False):
            identity = model['name'].encode('cp949') if legendary else b'Stock'
            u.mem_write(MACHINE+12, identity.ljust(32,b'\0'))
            start = len(lookups)
            call(u, 0x43ec40, [BATTLE, UNIT+0x28, UNIT, lookup_arg, lookup_arg+32], part)
            assert len(lookups)-start == (0 if legendary else 2), (chassis, direction, legendary, lookups[start:], hex(r(u,part+0x160)), hex(r(u,UNIT)), hex(r(u,UNIT+0x15c)))
            for action, local in (('std',0x164),('sht',0x1c4)):
                name = f'{chassis}{direction}{action}.nr2'
                frame = part+local
                data = int(assets[("eclipse-" if model["name"]=="일식의 파수기" else "")+name],16) if legendary else cache[name][0]
                assert r(u,frame+0x58) == data+52 and r(u,frame+0x54) == 0
                stock = cache[name][1]
                count = struct.unpack_from('<I',stock,4)[0]
                assert r(u,frame+8) == count
                for i in range(count):
                    call(u,0x413f80,[i,3],frame)
                    meta = r(u,frame+0x28)
                    raw_meta = bytes(u.mem_read(meta,144))
                    expected = stock[52+i*144:52+(i+1)*144]
                    assert raw_meta[4:12] == expected[4:12]
                    assert raw_meta[28:] == expected[28:]
                    x,y,mx,my = struct.unpack_from('<4i',raw_meta,12)
                    sprite = r(u,frame+0x30)
                    u.mem_write(BITS,b'\0'*(640*480))
                    call(u,0x404110,[320+x,240+y,sprite,0,0],DEST)
                    drawn = bytes(u.mem_read(BITS,640*480))
                    assert any(drawn)
                    if legendary:
                        # The same sprite is used by the native per-pixel
                        # hit test, including the new projectile origin.
                        w(u, part+0x134, frame)
                        w(u, part+0x18, 0)
                        hit = next(j for j,value in enumerate(drawn) if value)
                        assert call(u,0x43f7b0,[hit%640,hit//640],part)
                        if mx and my and (mx,my) != (-842150451,-842150451):
                            assert drawn[(240+my)*640+320+mx], (name,i,mx,my)
                    cases += 1
print(f'PASS {cases} native stock and legendary direction, action and frame cases')

