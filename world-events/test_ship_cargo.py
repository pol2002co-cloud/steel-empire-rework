"""Exercise the compiled large-hold merchant UI, high-value lots and legacy saves."""
from argparse import ArgumentParser
from pathlib import Path
from struct import pack, unpack
from test_exchange_ui import main
from test_expedition_native import CASH, HOURS, PARENT, no_armies, r, tp, w, xorshift
from test_expedition_save import load, save, setup_io


def check(u, s, a, trade):
    setup_io(u)
    no_armies(u)
    v = s+7256
    watch = v+40+7*4
    wine = v+40+8*4
    dock = (430,425,78,None)
    cargo = (430,425,111,None)
    buy = (450,365,118,None)
    sell = (450,365,119,None)
    maximum = (550,247,117,None)
    down = (534,214,134,None)
    up = (580,214,135,None)
    plus = (489,214,126,None)
    yes = (210,275,17,None)
    back = (575,26,1,None)
    close = (-1,0,1,None)

    def place(hull, mod):
        u.mem_write(v, pack('<10I', hull, 1, 0, 0, 0, 2, 100, mod, 0, 0)+bytes(96))

    def lot(address):
        cost, qty, source = unpack('<HBB', bytes(u.mem_read(address,4)))
        return cost + ((source >> 7) << 16), qty, source & 127

    w(u,CASH[0],100000000)
    for hull, hold in enumerate((60,108,72), 1):
        for mod in (0,1):
            place(hull,mod)
            initial = r(u,CASH[0])
            trade(dock,cargo,maximum,buy,yes,back,close)
            assert lot(wine) == ((initial-r(u,CASH[0]))//100, hold+24*mod, 1)

    # Fill the freighter with a high-value commodity. The second purchase
    # has a different unit price and must retain the full original basis.
    place(2,1)
    w(u,HOURS,0)
    cash = r(u,CASH[0])
    watches = ((300,105,109,None), (86,238,142,None))
    trade(dock,cargo,*watches,maximum,(534,214,134,'max-freight'),down,up,plus,buy,yes,maximum,buy,yes,
          (575,26,1,'full-hold'),close)
    cost = (cash-r(u,CASH[0]))//100
    assert 65535 < cost <= 132*900 and lot(watch)==(cost,132,1), (lot(watch),cost)
    assert save(u,0)
    load(u,0)
    assert lot(watch)==(cost,132,1)
    # The top bit cannot turn a local purchase into a foreign arrival.
    trade((558,429,77,None),(73,50,2,None),close)
    # Replacing the enlarged hold or buying more cannot overfill or charge.
    cash = r(u,CASH[0])
    trade(dock,(555,425,112,None),(440,250,122,None),back,close)
    trade(dock,cargo,(62,105,107,None),buy,back,close)
    assert lot(watch)==(cost,132,1) and r(u,v+28)==1 and r(u,CASH[0])==cash

    # Sell 25, then the balance. The remainder fits in the original 16 bits.
    w(u,v+4,6)
    w(u,PARENT+0x50,tp(6))
    arrival = (558,429,77,None)
    trade(arrival,(450,248,116,'sell-freight'),up,up,sell,yes,(575,26,1,'sold-part'),close)
    sold_cost = cost*25//132
    assert lot(watch)==(cost-sold_cost,107,1) and cost-sold_cost <= 65535
    assert r(u,s+4916+7*4)==sold_cost
    trade(arrival,sell,yes,back,close)
    assert not r(u,watch) and r(u,s+4916+7*4)==cost and r(u,s+4724+7*4)==132
    assert r(u,CASH[0])-cash == r(u,s+4820+7*4)*100

    # Pirate customs and losses must use the same 17-bit purchase basis.
    for action in (2,3):
        load(u,0)
        w(u,PARENT+0x50,tp(1))
        u.mem_write(v+8,pack('<4I',6,0,24,4))
        w(u,v+32,80)
        w(u,HOURS,12)
        w(u,s+8,next(i for i in range(1,1000) if xorshift(i)%100>=50))
        trade(dock,(435,244+36*action,130+action,None),back,close)
        if action==2:
            assert cash-r(u,CASH[0])==2500+100*((cost+19)//20)
            assert lot(watch)==(cost,132,1)
        else:
            assert cash==r(u,CASH[0]) and lot(watch)==(cost-cost*33//132,99,1)
    print('PASS six capacities, 132-unit purchase, saved basis, origin, refit, partial sales, pirate toll and loss')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--preview',type=Path)
    main(preview=parser.parse_args().preview,extra=check)
