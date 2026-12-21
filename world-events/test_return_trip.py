"""Round trip through actual purchase, arrival sale and the return ticket."""
import struct
from pathlib import Path
from test_exchange_ui import main
from test_expedition_native import CASH,PARENT,ap,r,station,tp,w

def check(u,s,a,trade):
    routes=(450,328,68,None)
    first=(552,154,71,None)
    accept=(193,275,17,None)
    close=(-1,0,1,None)
    pick=(521,430,76,None)
    plans=[]
    def inspect(board):
        if r(u,board+28)==5:
            plans.append(struct.unpack('<7i',u.mem_read(board+1148,28)))
    u.inspect_market=inspect
    start=r(u,CASH[0])
    trade((195,362,12,None),routes,first,accept,close)
    dest,back,out,home,*_=plans[-1]
    assert back>=0 and out>0 and home>0
    station(u,a,dest)
    w(u,PARENT+0x50,tp(dest))
    trade((346,366,16,None),(563,360,10,None),accept,
          (521,430,76,'home-offer'),(-1,0,18,'home-ticket'),
          pick,accept,(521,430,76,'home-loaded'),close,confirm=(1,))
    assert r(u,a+8)==tp(dest)
    lot=s+3460+4*back
    cost,qty,source=struct.unpack('<HBB',u.mem_read(lot,4))
    assert (qty,source)==(5,dest)
    assert r(u,s+7072+4)==dest and not r(u,s+7072+16)
    assert r(u,CASH[0])==start+out*500-cost*100
    assert r(u,s+7068)>>22==5
    station(u,a,1)
    w(u,PARENT+0x50,tp(1))
    trade((346,366,16,None),(563,360,10,None),accept,(-1,0,1,'home-sold'))
    assert r(u,CASH[0])==start+(out+home)*500
    assert r(u,s+7068)>>22==10 and not r(u,s+3456)
    print('PASS both legs, return dialog cancel, manual departure, profit', (out+home)*500, 'fame',10)

if __name__=='__main__':
    main(Path('../checks/039-preview'),check)
