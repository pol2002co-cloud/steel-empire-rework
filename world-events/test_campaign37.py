"""0.37 saves keep all three additions together. Uses memory-backed game I/O."""
from test_remnant_save import appendix, CURRENT, legacy_prefix
from test_expedition_save import HOURS, invoke, load, r, ready_save, save, state, w
import struct, zlib

MONTH, HISTORY, STARS = 4720, 5304, 7032
u = ready_save()
s = state(u)
assert CURRENT == 7664
month = r(u, HOURS) // 720 + 1
entry = s + MONTH + (month - 1) % 2 * 292
w(u, entry, month)
for g,qty,paid,cost in [(0,2,492,235),(7,3,125,394)]:
    for off,value in [(4,qty),(100,paid),(196,cost)]:
        w(u,entry+off+4*g,value)
for city,foe in [(2,1),(71,6)]:
    u.mem_write(s+HISTORY+24*city,struct.pack('<IIBBBB',23,14500,foe,1,9,4)+
                struct.pack('<IIBBBB',22,0,foe,2,0x9f,3))
for actor in [15,33,200,277]:
    addr=s+STARS+4*(actor//32)
    w(u,addr,r(u,addr)|(1<<(actor%32)))
expected = bytes(u.mem_read(s+MONTH,CURRENT-MONTH))
assert save(u,0) and save(u,1)
files=u.files['data']
raw=bytes(files['Steel0.Sav'])
assert appendix(raw)[MONTH:]==expected

def versioned(data):
    foot=list(struct.unpack('<8I',raw[-32:]))
    foot[3],foot[6]=len(data),zlib.crc32(data)
    foot[7]=zlib.crc32(struct.pack('<7I',*foot[:7]))
    return bytearray(raw[:foot[4]] + data + struct.pack('<8I',*foot))

files['Steel1.Sav']=versioned(legacy_prefix(appendix(raw),3968))
for _ in range(2):
    load(u,1)
    assert not any(u.mem_read(state(u)+MONTH,CURRENT-MONTH))
    load(u,0)
    assert bytes(u.mem_read(state(u)+MONTH,CURRENT-MONTH))==expected
    assert save(u,0)
    assert appendix(files['Steel0.Sav'])[MONTH:]==expected
print(f'PASS: 3968 -> {CURRENT}, two slots, two goods, two city histories and four favorites survive save/reload')

# A malformed value must not reach the UI even if the outer save checksum is valid.
for offset,value in [(STARS,1),(STARS+32,1<<22),(STARS+36,32),(STARS+36,(79<<22)|3),(HISTORY+24*71+8,7),(HISTORY+24*2+4,20001),(entry-s,0),(entry-s+4,0)]:
    broken=bytearray(appendix(raw))
    struct.pack_into('<I',broken,offset,value)
    files['Steel1.Sav']=versioned(broken)
    invoke(u,'we_load_game',1,1)
    assert not any(u.mem_read(state(u)+MONTH,CURRENT-MONTH)),offset
    load(u,0)
    assert bytes(u.mem_read(state(u)+MONTH,CURRENT-MONTH))==expected
print('PASS: invalid campaign fields isolated, valid slot still available')
