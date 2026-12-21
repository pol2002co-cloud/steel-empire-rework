"""Test actual F7 shipyard, launch, arrival and sale using the compiled modal."""
import argparse
import struct
from pathlib import Path

from test_exchange_ui import main
from test_expedition_native import CASH, HOURS, PARENT, invoke, no_armies, r, seed_for, tp, w


def check(u,s,a,trade):
    # Only the fleet is available. The town must not need a land garrison.
    no_armies(u)
    v=s+7256
    def ship(slot=0):
        return struct.unpack('<10I',u.mem_read(v+136*slot,40))
    def wine():
        return struct.unpack('<HBB',u.mem_read(v+40+8*4,4))
    def tick(hour):
        w(u,HOURS,hour)
        invoke(u,'we_tick',PARENT)
    def funds():
        return r(u,CASH[0]),r(u,CASH[1])
    w(u,CASH[0],800000)
    w(u,CASH[1],220)
    initial=funds()
    dock=(430,425,78,None)
    back=(575,26,1,None)
    close=(-1,0,1,None)
    yes=(210,275,17,None)
    cancel=(400,275,18,None)
    build=(480,360,110,'shipyard')
    # A declined commission must leave both cash and iron intact.
    trade(dock,build,(400,275,18,'commission'),back,close)
    assert not any(ship()) and funds()==initial
    trade(dock,build,yes,(575,26,1,'building'),close)
    hull,origin,dest,start,due,status,hp,*_=ship()
    assert (hull,origin,dest,status,hp)==(1,1,0,1,100) and due-start==24,ship()
    assert funds()==(initial[0]-90000,initial[1]-20)
    tick(due-1)
    assert ship()[5]==1
    tick(due+1)
    assert ship()[5]==2
    # Commissioned vessel may trade normally, without a carrier army.
    cargo=(430,425,111,'launched')
    buy=(450,365,118,'cargo-wine')
    before_preview=ship(),funds()
    trade(dock,(70,113,136,'chart'),(70,113,136,'preview'),cargo,buy,(400,275,18,'cargo-cancel'),back,close)
    assert not any(wine()) and (ship(),funds())==before_preview
    cash=funds()[0]
    trade(dock,cargo,buy,yes,(475,425,113,'cargo-loaded'),back,close)
    basis,qty,source=wine()
    assert basis and qty and source==1 and funds()[0]==cash-100*basis
    assert not any(u.mem_read(s+3456,900))
    # A local purchase has not arrived. The shortcut still leads to the
    # exchange ledger (its market tab is available), not to ship sales.
    trade((558,429,77,'ship-local'),(73,50,2,'ship-local-finder'),close)
    assert wine()==(basis,qty,source) and funds()[0]==cash-100*basis
    # Cancel and retry. The departure fee and RNG are consumed once.
    sail=(485,357,114,'sailing-route')
    w(u,s+8,seed_for(99))
    before=funds(),r(u,s+8)
    trade(dock,sail,(400,275,18,'sailing-confirm'),back,close)
    assert (funds(),r(u,s+8))==before and ship()[5]==2
    trade(dock,sail,yes,(575,26,1,'sailing'),close)
    hull,origin,dest,start,due,status,hp,mod,event,log=ship()
    assert dest>1 and due>start and status==3 and not event,ship()
    assert funds()[0]<before[0][0] and funds()[1]==before[0][1]
    tick(due-1)
    assert ship()[5]==3
    tick(due)
    assert ship()[1]==dest and ship()[5]==2 and 0<ship()[6]<100
    assert wine()==(basis,qty,source)
    # Local arrival shortcut must enter the ship cargo view and present a
    # sale ticket. A rejected ticket keeps exactly the original cost basis.
    w(u,PARENT+0x50,tp(dest))
    sale=(560,365,119,'unloading')
    arrived=(558,429,77,'arrived-ship')
    cash=funds()[0]
    trade(arrived,sale,cancel,back,close)
    assert funds()[0]==cash and wine()==(basis,qty,source)
    trade(arrived,sale,(210,275,17,'unload-confirm'),(575,26,1,'unloaded'),close)
    assert funds()[0]>cash and not any(wine()) and not any(u.mem_read(s+3456,900))
    assert r(u,s+4724+8*4)==qty and r(u,s+4916+8*4)==basis
    # Shipyard transactions affect the docked ship only, exactly once.
    yard=(570,425,112,None)
    repair=(125,293,120,'repair')
    expand=(420,172,121,None)
    retire=(100,355,125,'refit')
    cash,iron=funds()
    damage=100-ship()[6]
    trade(dock,yard,repair,yes,expand,yes,retire,cancel,back,close)
    assert ship()[6:8]==(100,1)
    assert funds()==(cash-400*damage-40000,iron)
    trade(dock,yard,retire,yes,back,close)
    assert not any(ship()) and funds()==(cash-400*damage-40000+45000,iron)
    # Two shipyards can be busy with different orders and delivery dates.
    cash,iron=funds()
    order=(480,360,110,None)
    trade(dock,(300,60,81,None),(140,230,85,None),order,yes,
          (490,60,82,None),(140,330,86,None),order,yes,(575,26,1,'fleet'),close)
    assert not any(ship()) and funds()==(cash-460000,iron-125)
    assert (ship(1)[0],ship(2)[0])==(2,3)
    assert (ship(1)[4]-ship(1)[3],ship(2)[4]-ship(2)[3])==(48,72)
    tick(ship(1)[4])
    assert (ship(1)[5],ship(2)[5])==(2,1)
    tick(ship(2)[4])
    assert (ship(1)[5],ship(2)[5])==(2,2)
    # Route recommendation is a five-unit quote. Opening cargo must select
    # both the recommended local good and quantity, without buying it yet.
    route=((300,60,81,None),(485,325,128,None))
    buy_offer=(450,365,118,'route-cargo')
    hold=v+136+40
    cash=funds()[0]
    trade(dock,*route,(485,357,114,'route-pick'),buy_offer,cancel,back,close)
    assert funds()[0]==cash and not any(u.mem_read(hold,96))
    trade(dock,*route,(430,425,111,None),buy_offer,(210,275,17,'route-order'),(575,26,1,'route-loaded'),close)
    goods=[(g,*struct.unpack('<HBB',u.mem_read(hold+4*g,4))) for g in range(24) if r(u,hold+4*g)]
    # Underhill to Odena, five silver ingots at 26,600 each.
    assert goods==[(14,1330,5,dest)] and funds()[0]==cash-133000,goods
    print('PASS F7 construction, cargo, crossing, arrival, sale, land isolation, repairs, refit, resale, fleet and route')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',type=Path)
    main(extra=check,**vars(parser.parse_args()))
