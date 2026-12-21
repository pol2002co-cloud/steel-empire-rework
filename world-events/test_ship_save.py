"""Exercise the actual save footer and city fleet, with optional read-only 0.39 slots."""
import struct
import sys
import zlib
from pathlib import Path

from test_expedition_save import SAVE_BYTES, invoke, load, r, ready_save, save, state, w
from test_remnant_save import appendix, legacy_prefix

FLEET, VESSEL = 7256, 136
assert SAVE_BYTES == FLEET + 3 * VESSEL <= 8192


def with_payload(raw, data):
    foot = list(struct.unpack('<8I', raw[-32:]))
    foot[3], foot[6] = len(data), zlib.crc32(data)
    foot[7] = zlib.crc32(struct.pack('<7I', *foot[:7]))
    return bytearray(raw[:foot[4]] + data + struct.pack('<8I', *foot))


def check_slots():
    u = ready_save()
    s = state(u)
    w(u, s+7068, (80 << 22) | 3)
    u.mem_write(s+3456, struct.pack('<IHBB', 28, 500, 5, 1))
    u.mem_write(s+7072, struct.pack('<5I', 28, 1, 27, 8, 2))
    for i in range(3):
        p = s+FLEET+i*VESSEL
        u.mem_write(p, struct.pack('<10I', i+1, 1, 0, 0, 0, 2, 98-i, 1, 0, 0))
        u.mem_write(p+40+8*4, struct.pack('<HBB', 400, 5, 1))
    assert save(u, 0) and save(u, 1)
    files = u.files['data']
    expected = appendix(bytes(files['Steel0.Sav']))
    assert len(expected) == SAVE_BYTES
    files['Steel1.Sav'] = with_payload(files['Steel1.Sav'], expected[:FLEET])
    for _ in range(2):
        load(u, 1)
        assert not r(u, s+SAVE_BYTES+4)
        assert bytes(u.mem_read(s, FLEET)) == expected[:FLEET]
        assert not any(u.mem_read(s+FLEET, SAVE_BYTES-FLEET))
        assert save(u, 1) and appendix(files['Steel1.Sav']) == expected[:FLEET]+bytes(3*VESSEL)
        load(u, 0)
        assert bytes(u.mem_read(s, SAVE_BYTES)) == expected
    print('PASS 7256-byte guild, convoy and cargo retained, three ship types and empty fleet isolated across slots')

    # Exactly 65,536 has a zero low word but a valid full basis.
    high = bytearray(expected)
    struct.pack_into('<HBB', high, FLEET+VESSEL+40+8*4, 0, 80, 129)
    files['Steel1.Sav'] = with_payload(files['Steel1.Sav'], high)
    load(u, 1)
    assert not r(u,s+SAVE_BYTES+4) and bytes(u.mem_read(s+FLEET,3*VESSEL)) == high[FLEET:]
    assert save(u, 1) and appendix(files['Steel1.Sav'])[FLEET:] == high[FLEET:]
    # Deliberately valid checksums to test semantic validation on all three ships.
    for i, offset, value in [
        (0, 0, 4), (1, 24, 101), (2, 40+8*4, 400 | 5<<16),
        (1, 40+8*4, 400 | 5<<16 | 129<<24),    # impossible high basis
        (1, 40+8*4, 400 | 5<<16 | 65<<24),     # reserved source bit
        (1, 40+8*4, 400 | 133<<16 | 1<<24),    # larger than max ship
    ]:
        broken = bytearray(expected)
        struct.pack_into('<I', broken, FLEET+i*VESSEL+offset, value)
        files['Steel1.Sav'] = with_payload(files['Steel1.Sav'], broken)
        load(u, 1)
        assert r(u, s+SAVE_BYTES+4) and not any(u.mem_read(s+FLEET, SAVE_BYTES-FLEET))
        load(u, 0)
        assert bytes(u.mem_read(s, SAVE_BYTES)) == expected
    print('PASS invalid hull type, hit points and cargo source rejected without affecting good slot')


def check_legacy_sizes():
    u = ready_save()
    s = state(u)
    assert save(u, 0)
    files = u.files['data']
    raw = bytes(files['Steel0.Sav'])
    payload = appendix(raw)
    for n in (340, 396, 400, 620, 984, 1000, 1080, 1336, 2416, 3456, 3888, 3968, 5936, FLEET):
        data = legacy_prefix(payload, n) if n < FLEET else payload[:n]
        files['Steel0.Sav'] = with_payload(raw, data)
        u.mem_write(s+FLEET, b'Z'*(SAVE_BYTES-FLEET))
        load(u, 0)
        assert not r(u, s+SAVE_BYTES+4) and not any(u.mem_read(s+FLEET, SAVE_BYTES-FLEET)), n
        assert save(u, 0) and len(appendix(files['Steel0.Sav'])) == SAVE_BYTES, n
    print('PASS all 14 legacy appendix sizes load without inherited ships and save at current size')


def check_copy(path):
    # Only the expansion payload is supplied by the copy. Native actors use the fixture.
    u = ready_save()
    raw = path.read_bytes()
    before = appendix(raw)
    assert len(before) == FLEET, path
    u.files['data']['Steel0.Sav'] = bytearray(raw)
    u.mem_write(state(u)+FLEET, b'Z'*(SAVE_BYTES-FLEET))
    invoke(u, 'we_load_game', 0, 1)
    s = state(u)
    assert not r(u, s+SAVE_BYTES+4), path
    assert bytes(u.mem_read(s+3456, 4624-3456)) == before[3456:4624], path
    assert bytes(u.mem_read(s+4720, FLEET-4720)) == before[4720:], path
    assert not any(u.mem_read(s+FLEET, SAVE_BYTES-FLEET)), path
    assert save(u, 0) and len(appendix(u.files['data']['Steel0.Sav'])) == SAVE_BYTES
    assert path.read_bytes() == raw
    print('PASS copied 0.39 appendix', path.name, '->', SAVE_BYTES)


if __name__ == '__main__':
    check_slots()
    check_legacy_sizes()
    for arg in sys.argv[1:]:
        check_copy(Path(arg))
