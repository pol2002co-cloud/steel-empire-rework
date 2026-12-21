from test_expedition_save import *
u=ready_save();ptr=state(u);w(u,PARENT,0x461954);w(u,ptr+1272,1)
backup=bytes(u.files['data']['Steel0.Sav'])
for i in range(6):
 u.files["pending_snapshot"]=snapshot(u)
 invoke(u,'we_tick',PARENT)
 assert r(u,ptr+1280)==(i+1)%5,(i,values(u,ptr+1272,4),list(u.files['data']))
 assert 'ReworkAuto%d.Sav'%(i%5+1) in u.files['data']
 assert bytes(u.files['data']['Steel0.Sav'])==backup
 invoke(u,'we_tick',PARENT)
 assert r(u,ptr+1280)==(i+1)%5
 shift(u,7)
assert len([k for k in u.files['data'] if k.startswith("ReworkAuto")])==5
print("PASS weekly five file rollover, manual saves untouched")

from pathlib import Path
Path('../checks/roundtrip-auto.sav').write_bytes(u.files["data"]["ReworkAuto1.Sav"])

import zlib
u=ready_save();s=state(u);w(u,s+1040,1);w(u,s+1272,1)
assert save(u)
raw=u.files['data']['Steel0.Sav'];foot=list(struct.unpack('<8I',raw[-32:]))
old=raw[foot[4]:foot[4]+1080]
foot[3]=1080;foot[6]=zlib.crc32(old);foot[7]=zlib.crc32(struct.pack('<7I',*foot[:7]))
u.files['data']['Steel0.Sav']=raw[:foot[4]]+old+struct.pack('<8I',*foot)
load(u)
assert r(u,state(u)+1040)==1 and not any(u.mem_read(state(u)+1080,SAVE_BYTES-1080))
print(f"PASS 1080 legacy to {SAVE_BYTES} current, no stale settings")

u=ready_save();s=state(u)
w(u,s+1284,3);w(u,s+1288,2)
u.mem_write(s+2360,bytes([2,5]))
u.mem_write(s+1233,bytes([4]))
u.mem_write(s+1336+25*16,bytes([0x27]*15+[2]))
u.mem_write(s+2372,bytes([7,65]))
assert save(u)
raw=u.files['data']['Steel0.Sav']
load(u);new=state(u)
assert bytes(u.mem_read(new+2360,2))==bytes([2,5])
assert bytes(u.mem_read(new+1336+25*16,16))==bytes([0x27]*15+[2])
assert bytes(u.mem_read(new+2372,2))==bytes([7,65])
foot=list(struct.unpack('<8I',raw[-32:]))
old=raw[foot[4]:foot[4]+1336]
foot[3]=1336;foot[6]=zlib.crc32(old);foot[7]=zlib.crc32(struct.pack('<7I',*foot[:7]))
legacy=raw[:foot[4]]+old+struct.pack('<8I',*foot)
Path('../checks/legacy-auto.sav').write_bytes(legacy)
u.files['data']['Steel0.Sav']=legacy
load(u)
assert r(u,state(u)+1284)==3 and not any(u.mem_read(state(u)+1336,SAVE_BYTES-1336))
print('PASS new queue, captives, guard data round trip and v0.23 upgrade')
