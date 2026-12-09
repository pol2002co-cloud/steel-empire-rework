"""Browse real F8 city reports with artwork present and unavailable."""
import struct
from test_expedition_native import ready, state, SAVE_BYTES
from test_world_event_simple import PARENT, CASH, G, army, invoke, r, w, tp, money, ROOT
from expedition_catalog import RECIPES, native_dealer_stock


def tag_destination(u,city):
    manager,head,node=0x13a4000,0x13a4040,0x13a4080
    w(u,0x48d394,manager);w(u,manager+4,head);w(u,manager+8,1)
    w(u,head,node);w(u,node,head);w(u,node+8,2);w(u,node+12,1);w(u,node+24,city)


def visit_market(city,missing):
    u=ready();tag_destination(u,city)
    save=state(u);before=bytes(u.mem_read(save,SAVE_BYTES)),money(u)
    u.data.update(answers=[2,0,1,0,3],missing_art=missing)
    examined=set();pages=[];menus=[]
    def answer(options):
        if options[0]=='도시명으로 찾기':return options.index('닫기')
        if '현지 시세/기체 시장' in options:return options.index('뒤로')
        assert options[-1]=='닫기',options
        menus.append(tuple(options))
        for index,label in enumerate(options):
            if label.endswith(('구매 가능','잠김')) and label not in examined:
                examined.add(label);return index
        if '다음 쪽' in options and options[0] not in pages:
            pages.append(options[0]);return options.index('다음 쪽')
        return options.index('닫기')
    u.data['answer_for']=answer
    invoke(u,'we_router',PARENT)
    assert not u.data['answers'] and before==(bytes(u.mem_read(save,SAVE_BYTES)),money(u))
    dialogs=u.data['texts']
    if missing:
        assert u.data['missing_scenes'] and not u.data.get('art_menus') and not u.data.get('art_scenes')
    else:assert len(u.data['selections'])==len(u.data['art_menus'])
    return menus,dialogs,examined,u.data.get('art_scenes',[])


def run():
    equipment=(ROOT/'extracted/Data.pak/machine.dat').read_bytes()
    models={}
    for model in (*range(1,17),22,23,24):
        start=4+(model-1)*240
        name=equipment[start:start+32].split(bytes(1))[0].decode('cp949')
        models[name]=(model,struct.unpack_from('<I',equipment,start+0x60)[0])
    custom={recipe['machine']:recipe['gold'] for recipe in RECIPES}
    native=native_dealer_stock()
    districts={
        (53,63):{13,14,16}, (9,65):{3,4,5}, (3,66):{6,7,9,11},
        (30,67):{8,10,12,15}, (26,69):{1,2,23}, (57,71):{22,24},
    }
    headquarters={hq for town,hq in districts}
    for city in (city for pair in districts for city in pair):
        district=next(assigned for pair,assigned in districts.items() if city in pair)
        expected=district|{model for model,_price in models.values() if native[city]&(1<<model)}
        if city in headquarters:expected.add(6 if city in (63,66,67) else 4)
        menus,dialogs,examined,scenes=visit_market(city,False)
        assert set(scenes)&{24,25} and examined
        assert visit_market(city,True)[:3]==(menus,dialogs,examined)
        if city==66:assert any('다음 쪽' in page for page in menus)
        offered=set()
        for label in examined:
            name,condition=label.rsplit(' / ',1);model,retail=models[name]
            offered.add(model)
            hq=city in headquarters
            cost=custom.get(model,retail)
            price=cost+cost//3 if hq else retail
            assert any(f'{name} / {price}겔더.' in text for _,text in dialogs),(city,model,price)
            if model in (4,6):assert condition=='구매 가능'
            if condition=='잠김':assert any(name+' / ' in line and ('해금' in line or '설계도' in line) for _,line in dialogs)
        assert offered==expected,(city,offered,expected)

    # The former compulsory F9 tribute explanation is now available at an HQ.
    u=ready(); tag_destination(u,63)
    u.data['answers']=[2,0,1,0,0,0]
    def hq_answer(options):
        if '상납금 조건' in options:return options.index('상납금 조건')
        if '현지 시세/기체 시장' in options:return options.index('뒤로')
        return options.index('닫기')
    u.data['answer_for']=hq_answer
    cash=money(u)
    invoke(u,'we_router',PARENT)
    assert any('15만 겔더' in text and '30만 겔더' in text for _,text in u.data['texts'])
    assert cash==money(u) and not u.data['answers']

    # Enemy and allied rosters share a detail screen, including the live strength.
    u=ready();city=2;tag_destination(u,city);a=0x13a0000;p=0x13a1000
    for off,value in ((0,2),(8,tp(city)),(0x14,8),(0x1c,17),(0x34,p)):w(u,a+off,value)
    u.mem_write(p+0x18,'호위대장'.encode('cp949')+bytes(1));w(u,tp(city)+0x50654+14*4,a)
    cash=money(u);before=r(u,army(1)+8)
    u.data['answers']=[2,0,1,0,0,0,0,2,4];u.data['default_answer']=-1
    invoke(u,'we_router',PARENT)
    body=' '.join(text for _,text in u.data['texts'])
    assert '타 세력 제8군단' in body and '호위대장 17명' in body and '아군 제4군단' in body
    assert 23 in u.data['art_scenes'] and 26 in u.data['art_scenes']
    assert not u.data['answers'] and money(u)==cash and r(u,army(1)+8)==before


    # Open the newly exposed list on the last garrison slot and the last personnel slot.
    u.mem_write(a+0x60,bytes(81*4))
    for slot in range(14):w(u,tp(city)+0x50654+slot*4,0)
    w(u,p+4,0);w(u,p+0x54,90);w(u,a+0x60+80*4,p)
    u.data['answers']=[2,0,1,0,0,1,2,4];u.data['texts'].clear()
    invoke(u,'we_router',PARENT)
    assert any('8군 호위대장' in txt for _,txt in u.data['texts']),ascii(u.data['texts'])
    head,node=0x13a1800,0x13a1820
    w(u,tp(city)+0x50a4c,head);w(u,head,node);w(u,node,head);w(u,node+8,p)
    u.data['answers']=[2,0,1,0,0,2,2,4];u.data['texts'].clear()
    invoke(u,'we_router',PARENT)
    assert any('용병 호위대장' in txt for _,txt in u.data['texts']),ascii(u.data['texts'])

if __name__=='__main__':
    run()
    print('PASS stock and HQ prices, design availability, all market pages, fallback, garrison roster and read-only city browsing')
