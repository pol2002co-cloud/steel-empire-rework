"""Exercise the compiled exchange from F7. Stub native modal construction only.
The renderer, hot zones, clicks, Escape, prices and cart are the shipped code.
Use --preview DIR to capture deterministic examples using the built-in font.
"""
from test_expedition_native import *
import test_command_ui as ui
import argparse
import re
from pathlib import Path
from PIL import Image


def main(preview=None, extra=None):
    u=ready()
    s=state(u)
    a=army(1)
    no_armies(u)
    station(u,a,1)
    w(u,r(u,a+0x34),14)
    u.mem_write(r(u,a+0x34)+0x18,'비트만'.encode('cp949')+b'\0')
    w(u,PARENT+0x50,tp(1))
    w(u,HOURS,0)
    w(u,PARENT+0x14,ui.SURFACE)
    w(u,0x487738,ui.POINT-0x18)
    towns=(ROOT/"extracted/Data.pak/town.dat").read_bytes()
    for i in range(1,63):
        offset=4+(i-1)*516
        u.mem_write(tp(i)+0x14,towns[offset:offset+32])
        country,_,flags=struct.unpack_from("<3I",towns,offset+32)
        w(u,tp(i)+8,country)
        w(u,tp(i)+0x10,flags)
    # A separate emulator keeps the slow event mocks off the rasterizer's
    # pixel loop. Its board/roster snapshot is refreshed before every click.
    v=ui.fixture()
    v.mem_map(0x1400000,0x40000)
    v.mem_map(0x2000000,0x3000000)
    v.mem_map(0x1500000,0x100000)
    bits=0x1500000
    pos=0x15a0000
    sf=0x15b0000
    v.mem_write(0x154f000,bytes(v.mem_read(ui.HANGUL,0x60000)))
    v.mem_write(0x1400000,bytes(u.mem_read(0x1400000,0x40000)))
    for i in range(1,74):
        v.mem_write(tp(i),bytes(u.mem_read(tp(i),0x100)))
    w(v,0x46019c,PRINTF)
    # GetModuleHandle, GetProcAddress and GetTickCount for the harbour's animation clock.
    for loc,code in ((0x15c0000,'b801000000c20400'),(0x15c0010,'b820005c01c20800'),(0x15c0020,'b8e8030000c3')):
        v.mem_write(loc,bytes.fromhex(code))
    w(v,0x460060,0x15c0000);w(v,0x460100,0x15c0010)
    captions=[]
    def fmt(v,pc,size,data):
        sp=v.reg_read(UC_X86_REG_ESP)
        dst=r(v,sp+4)
        pattern=name(v,r(v,sp+8))
        args=iter(range(12,128,4))
        def subst(m):
            if m[0]=='%%':return '%'
            n=r(v,sp+next(args))
            return name(v,n) if m[0]=='%s' else str(n if n<0x80000000 else n-0x100000000)
        result=re.sub(r'%[ds%]',subst,pattern).encode("cp949")
        if pattern.startswith('월간 거래 결산 /'):
            captions.append(result.decode("cp949"))
        v.mem_write(dst,result+b"\0")
        v.reg_write(UC_X86_REG_EAX,len(result));ret(v)
    v.hook_add(UC_HOOK_CODE,fmt,begin=PRINTF,end=PRINTF)
    script=[]
    frames=[]
    reports={}
    icons=set()
    if preview:preview.mkdir(exist_ok=True,parents=True)
    def modal(u,pc,size,data):
        d=u.reg_read(UC_X86_REG_ECX)
        sp=u.reg_read(UC_X86_REG_ESP)
        if pc==0x412f40 or pc==0x412fe0:
            ret(u);return
        if pc==0x413080:
            assert r(u,sp+4)==PARENT
            w(u,d+0x14,sf);ret(u,12);return
        if pc==0x413700:
            assert tuple(r(u,sp+4+i*4) for i in range(4))==(8,12,624,456)
            ret(u,16);return
        assert pc==0x413240 and script
        x,y,expected,title=script.pop(0)
        for loc,n in [(WORLD,0x10000),(ap(0),0x10000),(a,0x38000),(hero(0),0x10000),
                      (0x13d0000,0x10000),(s,SAVE_BYTES)]:
            v.mem_write(loc,bytes(u.mem_read(loc,n)))
        for i in range(1,74):
            v.mem_write(tp(i)+0x50654,bytes(u.mem_read(tp(i)+0x50654,60)))
        for loc in (HOURS,G+11*4,*CASH,0x48c3d8):w(v,loc,r(u,loc))
        for i in range(1,63):v.mem_write(tp(i),bytes(u.mem_read(tp(i),64)))
        ui.window(v,d,PARENT,(8,12,624,456),sf,0x15b1000)
        w(v,sf+0x50,bits);w(v,sf+20,0x154f000)
        w(v,d+0x28,1)
        if hasattr(u,'inspect_market'):u.inspect_market(r(u,d+0x3c))
        vt=r(v,d)
        v.mem_write(bits,bytes([91])*(ui.PITCH*480))
        ui.call(v,r(v,vt+4),this=d)
        pixels=bytes(v.mem_read(bits,ui.PITCH*480))
        for yy in range(480):
            line=pixels[yy*ui.PITCH:(yy+1)*ui.PITCH]
            assert not set(line[:8]+line[632:])-{91}
            if yy<12 or yy>=468:assert set(line)=={91}
        if title:
            frames.append(title)
            if title.startswith("catalog-"):
                for row in range(8):
                    top=12+121+row*26
                    icon=b"".join(pixels[y*ui.PITCH+24:y*ui.PITCH+44] for y in range(top,top+20))
                    assert len(set(icon))>3 and icon not in icons,(title,row)
                    icons.add(icon)
            if title.startswith("month"):
                reports[title]=b"".join(pixels[y*ui.PITCH+18:y*ui.PITCH+500] for y in range(141,388))
            if preview:
                im=Image.frombytes("P",(ui.PITCH,480),pixels).crop((0,0,640,480))
                im.putpalette((ROOT/"extracted/Data.pak/steel.pal").read_bytes()[:768])
                im.save(preview/(title+".png"))
        if x<0:
            # (-1, _) is Escape. (-2, vk) presses a key; expecting 0 means ignored.
            vk=27 if x==-1 else y
            w(v,ui.KEYBOARD+0x404+vk*4,1)
            ui.call(v,r(v,vt+8),this=d)
            assert not r(v,ui.KEYBOARD+0x404+vk*4),('key left behind',vk)
            if not expected:
                assert r(v,d+0x28)==1,('hidden key acted',vk,r(v,d+0x2c))
                x,y,expected,_=script.pop(0)
                assert x==-1
                w(v,ui.KEYBOARD+0x404+27*4,1);ui.call(v,r(v,vt+8),this=d)
        else:
            w(v,pos,x);w(v,pos+4,y)
            w(v,pos+0x14,2);ui.call(v,r(v,vt+12),pos,this=d)
            assert r(v,d+0x28)==1
            w(v,pos+0x14,4);ui.call(v,r(v,vt+12),pos,this=d)
        assert not r(v,d+0x28) and r(v,d+0x2c)==expected,(x,y,expected,r(v,d+0x2c))
        u.reg_write(UC_X86_REG_EAX,expected);ret(u)
    for pc in (0x412f40,0x413080,0x413700,0x413240,0x412fe0):
        u.hook_add(UC_HOOK_CODE,modal,begin=pc,end=pc)
    def trade(*actions,confirm=()):
        script.extend(actions)
        u.data.update(answers=[2 if r(u,PARENT+0x50)==tp(1) else 0,*confirm],default_answer=-1)
        assert invoke(u,'we_city_services',PARENT)
        assert not u.data["answers"] and not script
    if extra:
        return extra(u,s,a,trade)
    cash=r(u,CASH[0])
    trade((63,180,22,"prices"),(217,52,8,None),(451,82,44,"compare"),(583,386,47,"sources"),
          (432,384,46,None),(555,82,45,None),(73,50,2,"near"),(195,362,12,None),(448,360,9,None),(-1,0,18,"ticket"),
          (432,365,9,None),(170,270,17,None),(136,51,3,"loaded"),(113,109,30,"ledger"),(-1,0,1,None))
    cost,qty,src=struct.unpack('<HBB',u.mem_read(s+3460,4))
    assert qty==5 and src==1 and r(u,CASH[0])==cash-100*cost
    assert bytes(u.mem_read(s+4356,1))==bytes([5])
    station(u,a,38);w(u,PARENT+0x50,tp(38))
    trade((346,366,16,None),(563,360,10,"sell"),(190,267,17,None),(570,25,1,None))
    assert bytes(u.mem_read(s+3460,4))==bytes(4) and r(u,CASH[0])>cash
    assert frames==['prices','compare','sources','near','ticket','loaded','ledger','sell']
    # The monthly statement is reachable with an empty cargo hold.
    assert r(u,s+4720)==1 and r(u,s+4724)==5 and r(u,s+4916)==cost
    sold=bytes(u.mem_read(s+4720,584))
    trade((130,50,3,None),(397,388,58,None),(542,84,59,"month-current"),
          (403,84,58,"month-before-start"),(530,391,3,None),(-1,0,1,None))
    assert reports["month-current"]!=reports["month-before-start"]
    assert bytes(u.mem_read(s+4720,584))==sold
    # Weekly imbalance halves toward zero. A sale elsewhere must not reset it.
    shift(u,7)
    trade((63,180,22,None),(437,358,9,None),(182,275,17,None),(-1,0,1,None))
    assert bytes(u.mem_read(s+4356,1))==bytes([2])
    assert bytes(u.mem_read(s+4356+7*24,1))==bytes([255])
    trade((346,366,16,None),(563,360,10,None),(-1,0,18,None),(-1,0,1,None))
    assert bytes(u.mem_read(s+4720,584))==sold
    # Viewing a quote cannot dispatch a legion. A loaded carrier still needs
    # the original movement approval after clicking the comparison row.
    trade((198,50,8,None),(100,139,50,None),(-1,0,1,None),confirm=(1,))
    assert r(u,a+8)==tp(38)
    trade((198,50,8,None),(100,139,50,None),confirm=(0,))
    assert not r(u,a+8) and r(u,a+0x10)
    assert struct.unpack('<HBB',u.mem_read(s+3460,4))[1:]==(1,38)
    # Past sales follow the date, unsold goods always represent today's stock.
    shift(u,23)
    trade((130,50,3,None),(397,388,58,None),(542,84,59,"month-empty"),(-1,0,1,"month-last"))
    assert reports["month-empty"]==reports["month-before-start"]
    assert reports["month-last"]==reports["month-current"]
    shift(u,30)
    trade((130,50,3,None),(397,388,58,None),(542,84,59,"month-gap"),(-1,0,1,"month-stale"))
    assert reports["month-gap"]==reports["month-stale"]==reports["month-empty"]
    assert bytes(u.mem_read(s+4720,584))==sold
    # The stock HUD shows day 686574 as 1907-02-25. Month stamps
    # reserve zero, but years in this calendar have no such offset.
    w(u,HOURS,686574*24+6)
    trade((130,50,3,None),(397,388,58,None),(542,84,59,"month-calendar"),(-1,0,1,None))
    assert captions[-2:]==["월간 거래 결산 / 1907년 2월","월간 거래 결산 / 1907년 1월"]
    w(u,HOURS,1908*360*24)
    trade((130,50,3,None),(397,388,58,None),(542,84,59,None),(-1,0,1,None))
    assert captions[-2:]==["월간 거래 결산 / 1908년 1월","월간 거래 결산 / 1907년 12월"]
    assert bytes(u.mem_read(s+4720,584))==sold
    print('PASS monthly statement, date tabs, blank month, stale slots, cargo return, Escape and read-only navigation')
    print('PASS market UI, trends, purchase, ledger, sale, price decay, city sort, dispatch/cancel, clipping and Escape')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',type=Path)
    main(**vars(parser.parse_args()))
