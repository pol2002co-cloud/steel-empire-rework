"""Drive sailing, diversion and storm/pirate responses through the built game."""
from pathlib import Path
from struct import pack, unpack

from test_exchange_ui import main
from test_expedition_native import CASH, HOURS, PARENT, invoke, r, state, tp, w, xorshift
from test_expedition_save import load, ready_save, save, setup_io

FLEET, VESSEL, CREDIT = 7256, 136, 484
BUILD, DOCK, SAIL, PIRATE, STORM = range(1, 6)
WINE = 40 + 8*4
START = 2400


def place(u, ship, mode, event=0, hp=100):
    data = pack('<10I', 1, 1, 0 if mode==BUILD else 6, START, START+24, mode, hp, 0, event, 0)
    u.mem_write(ship, data + bytes(96))
    if mode!=BUILD:
        u.mem_write(ship+WINE, pack('<HBB', 400, 5, 1))


def cargo(u, ship):
    return unpack('<HBB', bytes(u.mem_read(ship+WINE, 4)))


def tick(u, hour):
    w(u, HOURS, hour)
    invoke(u, 'we_tick', PARENT)


def voyages():
    u = ready_save()
    s = state(u)
    p = s+FLEET
    cash = r(u, CASH[0])
    # ready_save gives town 6 the locked Axeros faction. Use Lightwave's town.dat record.
    w(u, tp(6)+8, 2)
    w(u, tp(6)+0x10, 4)
    place(u, p, SAIL)
    place(u, p+VESSEL, SAIL, 1)
    place(u, p+2*VESSEL, SAIL, 2)
    tick(u, START+11)
    assert all(r(u, p+i*VESSEL+20)==SAIL for i in range(3))
    assert save(u, 0)
    tick(u, START+12)
    assert r(u, p+VESSEL+20)==PIRATE and r(u, p+VESSEL+32)==80
    assert r(u, p+2*VESSEL+20)==STORM and r(u, p+2*VESSEL+32)==2
    assert save(u, 1)
    load(u, 0)
    assert [r(u, p+i*VESSEL+32) for i in range(3)]==[0,1,2]
    load(u, 1)
    assert [r(u, p+i*VESSEL+20) for i in range(3)]==[SAIL,PIRATE,STORM]
    tick(u, START+23)
    assert r(u,p+20)==SAIL
    tick(u, START+24)
    assert (r(u,p+20), r(u,p+4), r(u,p+24), r(u,p+36))==(DOCK,6,97,2)
    assert not any(u.mem_read(p+8,12))
    tick(u, START+96)
    assert [r(u, p+i*VESSEL+20) for i in range(3)]==[DOCK,PIRATE,STORM]
    assert all(cargo(u, p+i*VESSEL)==(400,5,1) for i in range(3))
    assert r(u,CASH[0])==cash and not any(u.mem_read(s+4720,584))
    w(u, tp(6)+0x10, 1)
    tick(u, START+97)
    assert (r(u,p+20),r(u,p+4),r(u,p+36))==(DOCK,1,3)
    load(u, 0)
    w(u, tp(6)+0x10, 1)
    w(u, s+1272, 32)  # block roaming armies and pirates
    place(u, p+2*VESSEL, BUILD)
    tick(u, START+24)
    for ship in (p,p+VESSEL):
        assert (r(u,ship+20),r(u,ship+4),r(u,ship+36))==(DOCK,1,3)
        assert cargo(u,ship)==(400,5,1)
    assert r(u,p+2*VESSEL+20)==DOCK and r(u,p+2*VESSEL+36)==1
    assert r(u,CASH[0])==cash
    print('PASS simultaneous sailings, halfway events, continued delay across saves, delivery without auto-sale, blockade return and shipbuilding')


def responses(u,s,a,trade):
    setup_io(u)
    p=s+FLEET
    w(u,HOURS,START+12)

    def choose(act, title=None):
        trade((430,425,78,None), (440,244+36*act,130+act,title),
              (580,25,1,None),(-1,0,1,None))

    place(u,p,STORM,2)
    cash=r(u,CASH[0])
    choose(0,'storm')
    wait_due=r(u,p+16)
    assert r(u,p+20)==SAIL and r(u,p+24)==100 and r(u,p+32)==24 and wait_due==START+48
    # Waiting through a storm does not reset the route, trigger a second event,
    # or wear the hull for the 24 hours at anchor.
    tick(u, START+24)
    assert save(u, 1)
    load(u, 1)
    assert r(u,p+20)==SAIL and r(u,p+32)==24 and r(u,p+16)==wait_due
    tick(u, wait_due-1)
    assert r(u,p+20)==SAIL and r(u,p+32)==24
    tick(u, wait_due)
    assert r(u,p+20)==DOCK and not r(u,p+32) and r(u,p+24)==97
    w(u,HOURS,START+12)
    place(u,p,STORM,2)
    choose(1)
    assert r(u,p+20)==SAIL and r(u,p+24)==82 and wait_due-r(u,p+16)==24
    assert r(u,CASH[0])==cash and cargo(u,p)==(400,5,1)

    place(u,p,PIRATE,80)
    w(u,CASH[0],4499)
    choose(2)
    assert r(u,p+20)==PIRATE and r(u,CASH[0])==4499
    w(u,CASH[0],cash)
    choose(2,'pirate')
    assert r(u,p+20)==SAIL and r(u,CASH[0])==cash-4500
    assert save(u,0)
    load(u,0)
    tick(u,r(u,p+16))
    assert r(u,p+20)==DOCK and r(u,CASH[0])==cash-4500

    place(u,p,PIRATE,80)
    w(u,HOURS,START+12)
    choose(1)
    hull,foe=r(u,p+24),r(u,p+32)
    assert r(u,p+20)==PIRATE and 86<=hull<=100 and 67<=foe<=71
    assert save(u,1)
    load(u,1)
    assert r(u,p+32)==foe and r(u,p+24)==hull
    while r(u,p+20)==PIRATE:
        before=r(u,p+32)
        choose(0)
        assert r(u,p+32)<before
    assert r(u,p+20)==SAIL and r(u,CASH[0])==cash-4500+7500
    assert save(u,0)
    for _ in range(2):
        load(u,0)
        tick(u,r(u,p+16))
        assert r(u,p+20)==DOCK and r(u,CASH[0])==cash-4500+7500
    assert not any(u.mem_read(s+4720,584))

    # A full treasury keeps the bounty owed, then pays what fits.
    owed=s+CREDIT
    assert r(u,owed)==0
    place(u,p,PIRATE,1)
    w(u,HOURS,START+12);w(u,CASH[0],1999999000)
    choose(0)
    assert r(u,p+20)==SAIL and r(u,CASH[0])==1999999000 and r(u,owed)==7500
    tick(u,START+13)
    assert r(u,CASH[0])==2000000000 and r(u,owed)==6500
    w(u,CASH[0],cash);tick(u,START+14)
    assert r(u,CASH[0])==cash+6500 and r(u,owed)==0
    w(u,CASH[0],cash)

    for lose in (False,True):
        place(u,p,PIRATE,80)
        w(u,HOURS,START+12)
        seed=next(i for i in range(1,1000) if (xorshift(i)%100>=75)==lose)
        w(u,s+8,seed)
        choose(3)
        assert cargo(u,p)==((240,3,1) if lose else (400,5,1))
        assert r(u,p+20)==SAIL and r(u,p+24)==(88 if lose else 100)
        assert r(u,p+16)==START+(30 if lose else 24)
        assert r(u,p+32)==(6 if lose else 0)
    place(u,p,PIRATE,80,hp=3)
    choose(0)
    assert r(u,p+20)==SAIL and r(u,p+24)==1 and cargo(u,p)==(240,3,1)
    assert r(u,p+16)==START+36 and r(u,p+32)==12
    print('PASS storm delay vs damage, fee refusal and settlement, saved cannon battle and bounty once, escape outcomes and emergency retreat')


if __name__=='__main__':
    voyages()
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',type=Path)
    main(parser.parse_args().preview,extra=responses)
