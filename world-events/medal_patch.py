"""Item 56 (white leaf medal): draw the leaf its name describes in the 32x32 sprite.

The stock art put a swastika on the disc. Only opaque pixels already stored in
the uncompressed sprite change, so every offset in patch104.pak stays valid.
Run after a full resource build; running it again changes nothing.
"""
from pathlib import Path
from archive import entries
from gallery_remaster import _frames
PAK=Path(__file__).resolve().parent/'package/patch104.pak'
LEAF=('...LLD','..LLLD','.LLDL.','.LDLL.','DDL...')   # rows 20..24, columns 13..18

def main():
    pak=bytearray(PAK.read_bytes())
    _,packed,base,size,_=next(e for e in entries(pak) if e[0]=='item.spr')
    assert not packed
    w,h,px,spans=list(_frames(bytes(pak[base:base+size])))[56]
    want=bytearray(px)
    for y in range(20,25):
        for x in range(12,20):
            if want[y*w+x] in (167,169):want[y*w+x]=162
    for y,row in enumerate(LEAF,20):
        for x,c in enumerate(row,13):
            if c!='.':want[y*w+x]={'L':160,'D':169}[c]
    for at,pos,n in spans:
        pak[base+at:base+at+n]=want[pos:pos+n]
    assert bytes(list(_frames(bytes(pak[base:base+size])))[56][2])==bytes(want)
    if pak!=PAK.read_bytes():PAK.write_bytes(pak);print('leaf medal written')
    else:print('leaf medal already present')
if __name__=='__main__':main()
