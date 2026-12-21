"""Exercise the F7 market, specialty catalogue, high bids, and import orders."""
import argparse
import struct
from pathlib import Path
from test_expedition_native import CASH, G, PARENT, army, r, station, tp, w
from test_exchange_ui import main


def check(u,s,a,trade):
    def lot(g):
        return struct.unpack("<HBB",u.mem_read(s+3460+4*g,4))

    def arrive(city):
        station(u,a,city)
        w(u,PARENT+0x50,tp(city))

    close=(-1,0,1,None)
    buy=(440,360,9,None)
    sell=(553,360,10,None)
    accept=(191,270,17,None)
    cash=r(u,CASH[0])
    # Every item has a distinct icon. The second page lists salt, an
    # import in Forum. It can be priced, but cannot be bought here.
    trade((211,80,62,"local"),(372,82,64,"catalog-1"),(372,82,64,"catalog-2"),
          (275,82,63,"catalog-3"),(51,156,21,None),(441,360,9,"fest"),
          (198,50,8,"blocked-buy"),(446,82,44,None),(-1,0,1,"salt-sources"))
    assert not lot(9)[1] and r(u,CASH[0])==cash

    trade((198,360,12,"local-wine"),buy,(195,273,17,"wine-ticket"),(-1,0,1,"loaded-wine"))
    cost,qty,src=lot(8)
    assert qty==5 and src==1 and r(u,CASH[0])==cash-100*cost
    arrive(8)
    trade((520,360,10,"imported"),accept,(-1,0,1,"wine-sold"))
    assert lot(8)[1:]==(4,1)
    trade((346,366,16,None),sell,accept,(130,50,3,None),(395,388,58,None),
          (401,390,64,"wine-month"),(-1,0,1,"month-third"))
    assert lot(8)==(0,0,0) and r(u,s+4724+4*8)==5 and r(u,s+4916+4*8)==cost

    # The ledger switches to a civilian convoy at this town. The selected
    # carrier gets its own 36 units of coffee, never the first legion.
    station(u,army(4),8)
    u.mem_write(r(u,army(4)+0x34)+0x18,"상인".encode("cp949")+b"\0")
    trade((130,50,3,None),(107,198,33,"carriers"),(272,362,15,"civilian"),
          buy,(191,270,17,"coffee-ticket"),close)
    assert not lot(10)[1]
    assert struct.unpack("<HBB",u.mem_read(s+3460+3*100+4*10,4))[1:]==(36,8)

    # Select the fourth legion still stationed in town 8 from Forum.
    # Check its local sale and return without relocating either commander.
    arrive(1)
    log=(130,50,3,None)
    trade(log,(107,198,33,"remote-carrier"),sell,accept,(458,52,67,"remote-sale"),close)
    assert struct.unpack("<HBB",u.mem_read(s+3460+3*100+4*10,4))[1:]==(35,8)
    assert r(u,PARENT+0x50)==tp(1) and r(u,army(4)+8)==tp(8) and r(u,a+8)==tp(1)
    # For an already-open duchy, each town sells a distinct third specialty.
    w(u,G+11*4,10)
    for city in (25,26,27):
        arrive(city)
        trade((51,183,22,None),(441,360,9,f"duchy-{city}"),accept,close)
        assert lot(city-4)[1:]==(1,city)
        trade(sell,accept,close)
        assert lot(city-4)==(0,0,0)

    # Follow the current event to a cheap source with an empty hold.
    # Clicking the quote must still require a separate movement approval.
    arrive(1)
    cash=r(u,CASH[0])
    order=(263,23,66,None)
    source=(465,213,65,"import-order")
    trade(order,source,close,confirm=(1,))
    assert r(u,a+8)==tp(1)
    trade(order,source,confirm=(0,))
    assert not r(u,a+8) and r(u,a+0x10) and not lot(9)[1] and r(u,CASH[0])==cash
    print("PASS 24 icons, import-only item, direct specialty trades, monthly pages, three duchy towns, event and empty pickup")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--preview",type=Path)
    main(extra=check,**vars(parser.parse_args()))
