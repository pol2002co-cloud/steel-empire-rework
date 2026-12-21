"""Drive arrival, picker, sale and guardrails through real F7 hot zones."""
import argparse
import struct
from pathlib import Path
from test_exchange_ui import main
from test_expedition_native import CASH, PARENT, army, r, station, tp, w, no_armies


def check(u,s,a,trade):
    arrived=(558,429,77,None)
    close=(-1,0,1,None)
    sell=(550,365,10,'arrival-ready')
    accept=(180,274,17,'arrival-confirm')
    ledger=(130,51,3,None)
    four=(130,195,33,None)
    boards=[]
    def inspect(board):
        boards.append(tuple(r(u,board+p) for p in (4,16,20,24,28)))
    u.inspect_market=inspect
    def cargo(no,g,units,source):
        h=s+3456+(no-1)*100
        w(u,h,r(u,r(u,army(no)+0x34)))
        assert r(u,h)
        u.mem_write(h+4+4*g,struct.pack('<HBB',90*units,units,source))
        return h+4+4*g

    # Even with a full local page and every price quote, both bottom
    # actions are reachable. No crew or inventory is required for lookup.
    no_armies(u)
    trade((553,428,77,'arrival-empty'),(-1,0,1,'arrival-none'))
    assert boards[-1][-1]==1
    station(u,a,1)
    local=cargo(1,0,3,1)
    station(u,army(4),1)
    mixed=cargo(4,0,1,1)
    imported=cargo(4,10,5,8)
    second=cargo(4,12,2,9)
    before=r(u,CASH[0])
    trade((550,430,77,'arrival-docked'),sell,(-1,0,18,'arrival-cancel'),close)
    assert boards[-1]==(tp(1),4,10,5,0)
    assert r(u,CASH[0])==before
    # Selecting another lot changes the quantity, without bypassing confirmation.
    trade(arrived,(100,180,22,None),close)
    assert boards[-1]==(tp(1),4,12,2,0)
    trade(arrived,sell,accept,(50,82,60,'arrival-sold'),(553,428,77,None),close)
    assert boards[-3]==boards[-1]==(tp(1),4,12,2,0)
    assert not r(u,imported) and all(r(u,p) for p in (local,mixed,second))
    assert r(u,CASH[0])>before and r(u,s+7068)>>22==5
    # Selecting a loaded army with a local purchase can still reach another
    # army's import. If two armies have imports the selected one wins.
    cargo(1,13,4,9)
    trade(arrived,close)
    assert boards[-1]==(tp(1),1,13,4,0)
    trade(ledger,four,arrived,close)
    assert boards[-1]==(tp(1),4,12,2,0)
    # Without a local arrival the picker follows the actual garrison.
    no_armies(u)
    station(u,army(4),8)
    trade(arrived,(120,196,33,'arrival-picker'),(-1,0,1,'arrival-remote'))
    assert boards[-1]==(tp(8),4,0,1,0) and r(u,PARENT+0x50)==tp(1)
    trade(ledger,four,close)
    assert boards[-1]==(tp(8),4,0,1,0)
    # In-transit and changed-command holds must not be sold.
    no_armies(u)
    w(u,army(4)+8,0)
    before=r(u,CASH[0])
    trade(arrived,four,(550,365,10,None),close)
    assert boards[-1][0]==tp(1) and r(u,CASH[0])==before
    station(u,army(4),1)
    w(u,s+3456+3*100,99)
    trade(arrived,four,(550,365,10,None),close)
    assert boards[-1][0]==tp(1) and r(u,CASH[0])==before and r(u,second)
    print('PASS arrival lookup, imported lots, crew choice, full-quantity sale, cancellation, remote ledger and guards')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',type=Path)
    main(extra=check,**vars(parser.parse_args()))
