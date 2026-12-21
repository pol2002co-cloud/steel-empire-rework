"""Exercise round-trip planning through the compiled F7 window and its clicks."""
import argparse
import struct
from pathlib import Path
from test_exchange_ui import main
from test_expedition_native import CASH, PARENT, ap, r, station, tp, w


def check(u,s,a,trade):
    path=(450,328,68,None)
    close=(-1,0,1,None)
    accept=(193,275,17,None)
    five=(195,362,12,None)
    pick=(552,154,71,None)
    plans=[]

    def inspect(board):
        # Exchange.ledger, .safe and .routes. The UI fixture receives the
        # completed plan at the real native modal boundary before drawing.
        if r(u,board+28)!=5:return
        assert r(u,board)==s
        g=r(u,board+20)
        rows=[]
        for offset in range(1148,1148+3*28,28):
            row=struct.unpack('<7i',u.mem_read(board+offset,28))
            city,back,out,home,risk,rev,distance=row
            if not city:continue
            assert 0<city<=62 and city!=28 and r(u,board+4)!=tp(city)
            assert not r(u,tp(city)+0x10)&1 and out>0 and distance>0
            assert 0<=risk<=85 and 0<=rev<=85
            assert (back==-1 and not home and not rev) or (0<=back<24 and back!=g and home>0)
            rows.append(row)
        assert len(set(row[0] for row in rows))==len(rows)
        safe=r(u,board+1144)
        assert safe in (0,1)
        keys=[((100-p)*(100-q) if safe else 0,x+y,-d) for _,_,x,y,p,q,d in rows]
        assert keys==sorted(keys,reverse=True)
        plans.append((g,safe,rows))

    u.inspect_market=inspect
    cash=r(u,CASH[0])
    seed=r(u,s+8)
    trade(five,path,(552,85,69,"routes-profit"),(447,85,70,"routes-safe"),close)
    gain,safe,again=plans[-3:]
    assert gain==again and gain[:2]==(8,0) and safe[:2]==(8,1)
    assert len(gain[2])==len(safe[2])==3 and gain[2]!=safe[2]
    assert any(t[3]>0 for t in gain[2])
    # The route card previews the whole manifest on each leg. A full
    # combat legion crosses the 12-unit threshold, without rerolling.
    trade((264,365,15,None),path,close)
    assert plans[-1][2]==[(t,b,x,y,min(85,p+15),min(85,q+15) if y else 0,d)
                          for t,b,x,y,p,q,d in gain[2]]
    prefs=r(u,s+1272)
    w(u,s+1272,prefs|32)
    trade(path,close)
    assert all(p==q==0 for _,_,_,_,p,q,_ in plans[-1][2])
    w(u,s+1272,prefs)
    trade(path,(552,284,73,None),(-1,0,18,"routes-cancel"),close)
    assert r(u,CASH[0])==cash and not r(u,s+3456) and r(u,s+8)==seed
    # Salt is an import in Forum. Neither a fake buy ticket nor an
    # imaginary profit based on buying in an unrelated town is allowed.
    trade((263,23,66,None),path,(-1,0,1,"routes-import"))
    assert plans[-1]==(9,0,[])
    trade(five,path,pick,accept,(-1,0,1,"routes-loaded"))
    lot=s+3460+4*8
    cost,qty,source=struct.unpack('<HBB',u.mem_read(lot,4))
    assert (qty,source)==(5,1) and r(u,CASH[0])==cash-cost*100
    assert r(u,a+8)==tp(1)
    # Adding one hundred gelder per unit to the lot lowers each outward
    # gain by exactly that amount. Reverse prices and risk are unchanged.
    base=plans[-1][2]
    u.mem_write(lot,struct.pack('<H',65000))
    trade(path,close)
    assert plans[-1][2]==[]  # Even a good return cargo cannot mask a loss.
    u.mem_write(lot,struct.pack('<H',cost+qty))
    trade(path,close)
    assert plans[-1][2]==[(t,b,x-1,y,p,q,d) for t,b,x,y,p,q,d in base]
    u.mem_write(lot,struct.pack('<H',cost))
    trade(path,(552,219,72,None),close,confirm=(1,))
    assert r(u,a+8)==tp(1)
    # A previously bought lot remains plannable in a non-producing town.
    station(u,a,8)
    w(u,PARENT+0x50,tp(8))
    trade(path,close)
    assert plans[-1][0]==8 and plans[-1][2]
    trade(path,pick,confirm=(0,))
    actor=r(u,a+0x10)
    assert not r(u,a+8) and actor and r(u,actor+0x50)==ap(plans[-1][2][0][0])
    assert r(u,CASH[0])==cash-cost*100
    print("PASS route profits, two-way risk order, origin and cargo cost, specialty import, confirmation and movement")


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',type=Path)
    main(extra=check,**vars(parser.parse_args()))
