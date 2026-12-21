"""Real appendix I/O including a 0.34.1 save with an outstanding order."""
from test_expedition_save import *
import zlib
u=ready_save()
s=state(u)
w(u,s+1040,1)
w(u,s+3456,28)
u.mem_write(s+3460,struct.pack('<HBB',900,5,1))
u.mem_write(s+4356,bytes([5]))
w(u,s+4620,r(u,HOURS)//24//7)
u.mem_write(s+4624,bytes([1,2,3]))
assert save(u)
hold=bytes(u.mem_read(s+3456,1184))
u.mem_write(s+3456,bytes(1184))
load(u)
assert bytes(u.mem_read(state(u)+3456,1184))==hold
raw=u.files['data']['Steel0.Sav']
foot=list(struct.unpack('<8I',raw[-32:]))
assert foot[3]==SAVE_BYTES
old=bytearray(raw[foot[4]:foot[4]+3456])
struct.pack_into('<II',old,16,5<<5,(1<<16)|(14<<20))
foot[3]=len(old)
foot[6]=zlib.crc32(old)
foot[7]=zlib.crc32(struct.pack('<7I',*foot[:7]))
u.files['data']['Steel0.Sav']=raw[:foot[4]]+old+struct.pack('<8I',*foot)
load(u)
s=state(u)
assert r(u,s+1040)==1 and r(u,s+16)==5<<5
assert not any(u.mem_read(s+3456,1184))
print('PASS markets, sieges and upgrade from 3456 with outstanding contract')
