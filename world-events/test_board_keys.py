"""Keyboard control of the market and harbour boards, through the compiled modal."""
from pathlib import Path
import sys
from test_exchange_ui import main
from test_expedition_native import *

def K(key,expected,title=None):
    return (-2,key if isinstance(key,int) else ord(key),expected,title)
ESC=(-1,0,1,None)
NO=(-1,0,18,None)
UP,DOWN,LEFT,RIGHT,PGUP,PGDN,ENTER=38,40,37,39,33,34,13

def check(u,s,a,trade):
    fleet=s+7256
    w(u,CASH[0],900000);w(u,CASH[1],200)
    cash=r(u,CASH[0])
    before=bytes(u.mem_read(s,SAVE_BYTES))
    # Hidden keys and Enter without an order do nothing and leave nothing behind.
    trade(K(ENTER,0),ESC)
    trade(K('Z',0),ESC)
    trade(K('X',0),ESC)
    trade(K('9',0),ESC)
    assert r(u,CASH[0])==cash and bytes(u.mem_read(s,SAVE_BYTES))==before
    # Rows, arrows, quantity, cancel. Nothing is bought without Enter.
    trade(K('3',22,'keys-market'),K(DOWN,23),K(UP,22),K(UP,21),K(RIGHT,14),K(RIGHT,14),K(LEFT,13),
          K('B',9),K('S',0,'keys-ticket'),NO,K('1',20),K(UP,0),ESC)
    assert r(u,CASH[0])==cash
    trade(K('1',20),K(RIGHT,14),K('B',9),K(ENTER,17),K('N',16),K('S',10),NO,
          K('L',3),K('T',2),K('C',8),K('W',44),K('E',45,'keys-city'),K(PGDN,47),K(PGUP,46),
          K('R',0),ESC)
    trade(K('R',68,'keys-route'),K('W',69),K('Q',70),K('V',74,'keys-guild'),K('T',2),ESC)
    cost,qty,src=struct.unpack('<HBB',u.mem_read(s+3492,4))
    assert qty==2 and src==1 and r(u,CASH[0])==cash-100*cost
    # Harbour: build with keys, then sail with keys after the hull is ready.
    # Closing the harbour returns to the market, so Escape is pressed twice.
    trade(K('P',78),K('2',85,'keys-build'),K('1',84),K('B',110),NO,K('B',110),K(ENTER,17),ESC,ESC)
    assert r(u,fleet)==1
    w(u,HOURS,r(u,fleet+16)+1);invoke(u,'we_tick',PARENT)
    trade(K('P',78),K(RIGHT,106,'keys-harbour'),K(LEFT,105),K('A',138),K('F',139),K('W',81),K('Q',80),
          K('T',111),K('2',141),K(DOWN,142),K(UP,141),K(RIGHT,126),K(LEFT,127),K('M',117),K('1',140),
          K('B',118,'keys-hold'),K(ENTER,17),K('T',113),K('Y',112,'keys-map'),K('2',122,'keys-yard'),NO,K('T',113),
          K('G',114),NO,ESC,ESC)
    assert r(u,fleet+20)==2,'a cancelled voyage must stay docked'
    trade(K('P',78),K('G',114),K(ENTER,17),ESC,ESC)
    assert r(u,fleet+20)==3
    # Storm and pirate orders act at once, so an arrow must never give one.
    hull=bytes(u.mem_read(fleet,136))
    for state,event in ((5,2),(4,80)):
        u.mem_write(fleet,hull);w(u,fleet+20,state);w(u,fleet+32,event)
        before=bytes(u.mem_read(fleet,136))
        trade(K('P',78),K(DOWN,0),ESC,ESC)
        assert bytes(u.mem_read(fleet,136))==before,'an arrow gave an order at sea'
    # Buying what the route finder suggests always leaves the fee to sail.
    for cash in (60000,140000,220000,300000,460000,660000):
        u.mem_write(fleet,hull);w(u,fleet+4,1);w(u,fleet+20,2);w(u,fleet+8,0);w(u,CASH[0],cash)
        u.mem_write(fleet+40,bytes(96))
        trade(K('P',78),K('R',128),K('G',114),K('B',118),K(ENTER,17),ESC,ESC)
        trade(K('P',78),K('G',114),K(ENTER,17),ESC,ESC)
        assert r(u,fleet+20)==3,('stranded with cargo',cash)
    print('PASS market and harbour keys, hidden keys, cancel, confirm only by Enter')
if __name__=='__main__':
    main(preview=Path(sys.argv[1]) if len(sys.argv)>1 else None,extra=check)
