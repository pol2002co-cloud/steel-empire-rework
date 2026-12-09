"""Native F8 navigation, civilian tour cards and route choice regression tests."""
from test_world_event_simple import (
    fresh, simple_card, route, invoke, money, status, slot, army, r, w, tp, G, HOURS, PARENT,
)


def run():
    # The journal can be browsed without accepting, settling, or rerolling the visible offer.
    u=fresh()
    simple_card(u,6)
    ledger, purse = slot(u), money(u)
    route(u,[1,3, 2,0, 3, 2,1,4, 2,0, 0,4,4])
    menus=u.data['selections']
    assert any('21/21' in row[3] for row in menus if len(row)==5)
    assert any('2/2' in row[3] and '현장 선택' in row[3] for row in menus if len(row)==5)
    assert any(title=='선택에 따른 보상' for title,_ in u.data['texts'])
    assert len(menus)==len(u.data['art_menus'])
    assert ledger==slot(u) and money(u)==purse

    # Each filter displays only its goal group, and cancel goes back to the same page.
    for group, title, scene in ((1,'방문/점령',26),(2,'교역/납품',11),(3,'건설/연구',13),(4,'현장 선택',4)):
        u=fresh()
        route(u,[1,3,2,1,group,2,-1,4,4])
        rows=[row for row in u.data['selections'] if len(row)==5 and title in row[3] and '1/' in row[3]]
        assert len(rows)==2 and rows[0]==rows[1] and scene in u.data['art_menus']

    # Monthly notices and an unassigned troupe both have dedicated illustrations.
    u=fresh();w(u,HOURS,4*720)
    route(u,[2,2])
    assert u.data['art_scenes']==[10,5]
    u=fresh();route(u,[2,1,2])
    assert u.data['art_scenes']==[27] and u.data['art_menus'][-1]==27
    assert any('군단 미지정' in text for _,text in u.data['texts'])
    assert r(u,G+82*4)==0

    u=fresh();a=army(4)
    w(u,G+82*4,(3<<13)|(1<<2)|(4<<9))
    route(u,[2,1,2])
    dancers={r(u,a+0x60+i*4) for i in range(81)}
    count=sum(1 for p in dancers if p and r(u,p+4)==0 and r(u,p+0x38)==13 and r(u,p+0x54)>0)
    assert count>0
    assert any('제4군단' in t and f'댄서 {count}명' in t and '휴식 3일' in t for _,t in u.data['texts'])

    # Canceling a route keeps the original order and the event beneficiary unassigned.
    u=fresh();simple_card(u,6);invoke(u,'we_test_accept',PARENT,0,0)
    before=slot(u);route(u,[1,0,0,0,1,4])
    assert 26 in u.data['art_menus'] and slot(u)[2:5]==before[2:5] and status(u)==2


if __name__=='__main__':
    run()
    print('PASS event ledger group/previous, illustrated monthly and tour cards, and order cancellation')
