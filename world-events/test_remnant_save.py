"""Native 0.35 appendix upgrades, six saved remnant parties, and slot isolation.

Optional .Sav arguments are read into the fixture's in-memory file API. Only
their expansion data goes through we_load_game, not the base-world decoder.
"""
import struct
import sys
import zlib
from pathlib import Path

from test_expedition_save import HOURS, invoke, load, r, ready_save, save, state, w, SAVE_BYTES

OLD, CURRENT = 4640, SAVE_BYTES

def legacy_prefix(data,size):
    """Encode the eight-product prefix of current test data for old save fixtures."""
    result=bytearray(data[:3456])
    for i in range(9):
        offset=3456+i*100
        result.extend(data[offset:offset+36])
    for i in range(11):
        offset=4356+i*24
        result.extend(data[offset:offset+8])
    result.extend(data[4620:4720])
    for i in range(2):
        offset=4720+i*292
        result.extend(data[offset:offset+4])
        for c in range(3):
            start=offset+4+c*96
            result.extend(data[start:start+32])
    result.extend(data[5304:7072])
    assert len(result)==5936
    return bytes(result[:size])


def appendix(raw):
    foot = struct.unpack('<8I', raw[-32:])
    data = raw[foot[4]:-32]
    assert len(data) == foot[3]
    assert zlib.crc32(raw[:16]) == foot[5]
    assert zlib.crc32(data) == foot[6]
    assert zlib.crc32(raw[-32:-4]) == foot[7]
    return data


def roundtrip():
    u = ready_save()
    s = state(u)
    w(u, s+1040, 1)
    u.mem_write(s+3456, struct.pack('<IHBB', 28, 900, 5, 1))
    u.mem_write(s+4356, bytes([5]))
    w(u, s+4620, r(u, HOURS)//24//7)
    u.mem_write(s+4624, bytes([1, 2, 3]))
    day = r(u, HOURS)//24
    parties = b''.join(struct.pack('<III', day+i+1, 12+i, stage)
                       for i, stage in enumerate((1, 2, 3, 4, 1, 3)))
    parties += struct.pack('<II', 0, 0x410321)
    u.mem_write(s+OLD, parties)
    expected = bytes(u.mem_read(s+3456, CURRENT-3456))
    assert save(u, 0) and save(u, 1)
    files = u.files['data']
    raw = files['Steel1.Sav']
    assert appendix(raw)[3456:] == expected
    # The preceding release ended at the 16 siege bytes.
    foot = list(struct.unpack('<8I', raw[-32:]))
    old = legacy_prefix(appendix(raw),3888)
    foot[3], foot[6] = len(old), zlib.crc32(old)
    foot[7] = zlib.crc32(struct.pack('<7I', *foot[:7]))
    files['Steel1.Sav'] = raw[:foot[4]] + old + struct.pack('<8I', *foot)
    for _ in range(2):
        load(u, 1)
        assert r(u, state(u)+1040) == 1
        assert u.mem_read(state(u)+3456, OLD-3456) == expected[:OLD-3456]
        assert not any(u.mem_read(state(u)+OLD, CURRENT-OLD))
        load(u, 0)
        assert u.mem_read(state(u)+3456, CURRENT-3456) == expected
    load(u, 1)
    assert save(u, 1)
    assert appendix(files['Steel1.Sav'])[3456:] == expected[:OLD-3456]+bytes(CURRENT-OLD)
    print(f'PASS 3888 -> {CURRENT}, cargo, demand, siege, six remnant parties and notices, two slots')


def read_old_appendix(path):
    u = ready_save()
    raw = bytearray(path.read_bytes())
    expected = bytearray(appendix(raw))
    length = len(expected)
    assert length in (3456,3888,3968,5936), path
    expected.extend(bytes(CURRENT-length))
    # nation_sync marks already claimed or paid capitals fully breached.
    for i, flags in enumerate(expected[1336:1346]):
        if flags & 5:
            if length >= 3888: expected[3878+i] = 3
    u.files['data']['Steel0.Sav'] = raw
    u.mem_write(state(u)+OLD, b'Z'*(CURRENT-OLD))
    invoke(u, 'we_load_game', 0, 1)
    upgraded=bytes(u.mem_read(state(u),CURRENT))
    assert legacy_prefix(upgraded,length) == expected[:length], path
    for i in range(9):assert not any(upgraded[3456+i*100+36:3456+(i+1)*100])
    for i in range(11):assert not any(upgraded[4356+i*24+8:4356+(i+1)*24])
    assert not any(upgraded[7072:])
    assert save(u, 0)
    assert appendix(u.files['data']['Steel0.Sav']) == upgraded, path
    print('PASS copied appendix', path.name, length, '->', CURRENT)


if __name__ == '__main__':
    roundtrip()
    for name in sys.argv[1:]:
        read_old_appendix(Path(name))
