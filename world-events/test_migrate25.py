from test_expedition_save import *
import zlib,struct
u=ready_save();s=state(u)
w(u,s+1304,1);w(u,s+1312,25);w(u,tp(25)+8,3)
w(u,s+3412,3);w(u,s+3408,5);u.mem_write(s+3416,bytes([3,32,5,6]))
u.mem_write(s+2372,bytes([7,51]));u.mem_write(s+2416,bytes([6,32]))
assert save(u)
raw=u.files['data']['Steel0.Sav'];foot=list(struct.unpack('<8I',raw[-32:]))
assert foot[3]==SAVE_BYTES
load(u);s=state(u)
assert r(u,tp(25)+8)==12 and r(u,tp(25)+0x10)&1
assert list(u.mem_read(s+3416,4))==[3,32,5,6] and r(u,s+3408)==5 and list(u.mem_read(s+2416,2))==[6,32]
print(f"PASS {SAVE_BYTES} save roundtrip, restore occupation, officers, captives and work orders")
old=raw[foot[4]:foot[4]+2416]
foot[3]=2416;foot[6]=zlib.crc32(old);foot[7]=zlib.crc32(struct.pack('<7I',*foot[:7]))
legacy=raw[:foot[4]]+old+struct.pack('<8I',*foot)
w(u,tp(25)+8,3);w(u,tp(25)+0x10,0)
u.files['data']['Steel0.Sav']=legacy
load(u);s=state(u)
assert not r(u,s+SAVE_BYTES+4) and not any(u.mem_read(s+2416,996)) and r(u,s+3412)==3
assert list(u.mem_read(s+2372,2))==[7,51] and not any(u.mem_read(s+3416,40))
assert r(u,tp(25)+8)==12 and r(u,tp(25)+0x10)&1
print('PASS v0240 save migration with invasion in progress')
