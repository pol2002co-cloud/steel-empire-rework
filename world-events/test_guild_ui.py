"""Exercise investment clicks and migrate the formerly reserved save word."""
from pathlib import Path
from test_exchange_ui import main
from test_expedition_save import ready_save, save, load
from test_expedition_native import CASH, w, r, state

GUILDS=7068

def exercise(u,s,a,trade):
    addr=s+GUILDS
    cash=CASH[0]
    path=(456,328,68,'trade-counter')
    guild=(543,377,74,'trade-planner')
    invest=(438,382,75,'guild')
    approve=(224,275,17,'guild-ticket')
    cancel=(-1,0,18,None)
    close=(-1,0,1,None)
    w(u,cash,500000)
    assert not r(u,addr)
    trade(path,guild,invest,cancel,close)
    assert not r(u,addr) and r(u,cash)==500000
    trade(path,guild,invest,approve,(438,382,75,'guild-first'),(-1,0,1,'guild-low-fame'))
    assert r(u,addr)==1 and r(u,cash)==450000
    w(u,addr,20<<22|1)
    w(u,cash,119999)
    trade(path,guild,invest,close)
    assert r(u,addr)==20<<22|1 and r(u,cash)==119999
    w(u,cash,120000)
    trade(path,guild,invest,approve,close)
    assert r(u,addr)==20<<22|2 and not r(u,cash)
    w(u,cash,240000)
    w(u,addr,80<<22|2)
    trade(path,guild,invest,approve,(438,382,2,'guild-max'),close)
    assert r(u,addr)==80<<22|3 and not r(u,cash)
    trade(path,guild,(53,381,68,None),(30,55,2,None),close)
    assert r(u,addr)==80<<22|3 and not r(u,cash)
    print('PASS investment, escape, insufficient fame and cash, all grades, navigation')

def persistence():
    u=ready_save()
    s=state(u)
    w(u,s+7064,1<<21)
    assert save(u,0)
    for mask in (0xffffffff,0b11001001001 | (80<<22)):
        w(u,s+GUILDS,mask)
        assert save(u,1)
        load(u,0)
        assert not r(u,state(u)+GUILDS)
        load(u,1)
        assert r(u,state(u)+GUILDS)==mask and r(u,state(u)+7064)==1<<21
        assert not r(u,state(u)+7072)
    print('PASS 11 guilds, max fame, isolated slots, adjacent favorite and convoy fields intact')

if __name__=='__main__':
    main(Path('../checks/039-preview'),exercise)
    persistence()
