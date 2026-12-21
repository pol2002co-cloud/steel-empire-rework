"""Run the game map's mouse, keyboard, draw and dispatch callbacks in Unicorn."""
from test_expedition_native import *
from test_command_ui import window, call, PITCH
from PIL import Image
import argparse
import struct

SURF, KEYBOARD, EVENT = 0x1800000, 0x1802000, 0x1803000
HANGUL, LATIN, BITS = 0x1810000, 0x1880000, 0x1900000
MODAL, STOP_AT = 0x413240, 0x5ff000
PATTERN = bytes([94]) * PITCH * 480


def simulate(preview=None):
    u=ready()
    u.mem_map(SURF, 0x180000)
    s = state(u)
    # A real F7 -> forum command -> defense -> dominion -> capitals route.
    w(u, PARENT+0x50, tp(1))
    w(u, s+1040, 1)
    w(u, G+94*4, 0x43504e31)
    w(u, G+96*4, 1)
    w(u, G+10*4, 10)
    w(u, tp(2)+8, 2)
    w(u, tp(6)+8, 2)
    for i, city in enumerate((6,1,63,1),1):
        station(u,army(i),city)
    for i, name_ in ((2,"미디어웨이브"),(6,"라이트웨이브"),(7,"칸지스"),(63,"블랙파워용병단"),(65,"화이트저스용병단")):
        u.mem_write(tp(i)+0x14,name_.encode("cp949")+b"\0")
    u.mem_write(hero(1)+0x18, "비트만".encode("cp949")+b"\0")
    u.mem_write(hero(3)+0x18, "에린".encode("cp949")+b"\0")
    fonts = next(x for x in pe.DIRECTORY_ENTRY_RESOURCE.entries if str(x.name) == "FONTS")
    for code, addr in ((128,HANGUL),(127,LATIN)):
        rec = next(x for x in fonts.directory.entries if x.id == code).directory.entries[0].data.struct
        u.mem_write(addr, bytes(pe.get_data(rec.OffsetToData,rec.Size)[8:]))
    window(u,PARENT,0,(0,0,640,480),SURF+256,SURF+520)
    w(u,0x487738,EVENT-24)
    w(u,0x487f3c,KEYBOARD)

    # Stub the desktop window allocation, DirectDraw and modal pump only.
    def border(u,pc,size,data):
        if pc == 0x413080:
            window(u,u.reg_read(UC_X86_REG_ECX),PARENT,(8,8,463,121),SURF,SURF+700)
            for off,ptr in [(20,HANGUL),(24,LATIN),(0x50,BITS)]:
                w(u,SURF+off,ptr)
            ret(u,12)
        else:
            ret(u)
    for pc in (0x412f40,0x413080,0x412fe0,0x403a70,0x403a90):
        u.hook_add(UC_HOOK_CODE,border,begin=pc,end=pc)

    u.data["answers"]=[4,3,4,3]
    sp=0x13e0000
    w(u,sp,STOP_AT)
    w(u,sp+4,PARENT)
    u.reg_write(UC_X86_REG_ESP,sp)
    u.emu_start(int(EX['we_city_services'],16),MODAL,count=3000000)
    assert not u.data["answers"] and u.reg_read(UC_X86_REG_EIP)==MODAL, u.data['selections']
    dlg=u.reg_read(UC_X86_REG_ECX)
    assert values(u,dlg+4,4)==[8,8,624,464]
    vtbl=r(u,dlg)
    paint,keys,mouse=values(u,vtbl+4,3)
    # Preserve the caller's register frame between events.
    frame=u.context_save()

    def selection():
        return tuple(values(u,dlg+0x40,2))

    def key(k):
        w(u,KEYBOARD+0x404+4*k,1)
        call(u,keys,this=dlg)
        assert r(u,KEYBOARD+0x404+4*k)==0

    def point(x,y,flags):
        w(u,EVENT,x)
        w(u,EVENT+4,y)
        w(u,EVENT+0x14,flags)
        call(u,mouse,EVENT,this=dlg)

    def click(x,y):
        point(x,y,2)
        point(x,y,4)

    def resume(answer,*tail,end=MODAL):
        nonlocal frame
        assert r(u,dlg+0x2c)==answer and not r(u,dlg+0x28)
        u.context_restore(frame)
        u.data["answers"]=list(tail)
        u.reg_write(UC_X86_REG_EAX,answer)
        ret(u)
        u.emu_start(u.reg_read(UC_X86_REG_EIP),end,count=3000000)
        assert u.reg_read(UC_X86_REG_EIP)==end and not u.data["answers"], (u.data["answers"],u.data["texts"][-1:])
        if end==MODAL:
            assert u.reg_read(UC_X86_REG_ECX)==dlg
            # The original modal pump sets active=1 on each fresh entry.
            w(u,dlg+0x28,1)
            w(u,dlg+0x2c,0xffffffff)
            frame=u.context_save()

    def draw(label):
        u.mem_write(BITS,PATTERN)
        call(u,paint,this=dlg)
        data=bytes(u.mem_read(BITS,len(PATTERN)))
        assert data!=PATTERN
        for y in range(480):
            left,right=(8,632) if 8<=y<472 else (0,0)
            row=y*PITCH
            assert data[row:row+left]==PATTERN[row:row+left]
            assert data[row+right:row+PITCH]==PATTERN[row+right:row+PITCH]
        if preview:
            preview.mkdir(parents=True,exist_ok=True)
            img=Image.frombytes("P",(PITCH,480),data).crop((0,0,640,480))
            img.putpalette((ROOT/"extracted/Data.pak/steel.pal").read_bytes()[:768])
            img.save(preview/(label+".png"))

    w(u,dlg+0x28,1)
    assert selection()==(0,2)
    draw('capital')
    click(14+116*3//2,84+77*10//9)
    assert selection()==(0,7)
    key(37)
    assert selection()==(0,2)
    # The indicated consolidation town is a true map target, not a decoration.
    click(14+193*3//2,84+36*10//9)
    assert selection()==(1,6)
    key(ord('1'))
    click(490,309)
    resume(11)
    assert selection()==(1,6)
    before=r(u,CASH[0])
    point(430,270,2)
    point(440,350,4)
    assert r(u,CASH[0])==before and r(u,dlg+0x2c)!=10
    click(430,270)
    resume(10,1)
    assert r(u,CASH[0])==before and r(u,s+716+6*4)==0
    click(430,270)
    resume(10,0)
    assert r(u,CASH[0])==before-200000 and r(u,s+716+6*4)==1
    click(430,310)
    resume(11,2)
    assert r(u,CASH[0])==before-300000 and u.mem_read(s+1208+6,1)[0]==2
    draw('defense')
    # History overlays the normal action hit targets, including on empty rows.
    click(552,96)
    click(430,260)
    assert r(u,dlg+0x28) and r(u,CASH[0])==before-300000
    key(27)
    assert r(u,dlg+0x28)
    # Two failures for the same town. Only the most recent is active.
    def record(city, row, day, kind, levels, flags):
        u.mem_write(s+5304+city*24+row*12,struct.pack('<IIBBBB',day,0,1,kind,levels,flags))
    record(6,1,100,1,0x15,14)
    record(6,0,107,2,0x15,6)
    w(u,s+1304,1)
    w(u,s+1312,6)
    w(u,s+3412,2)
    click(552,96)
    click(441,397)
    assert r(u,dlg+0x28) and not r(u,s+968)
    point(440,240,0)
    draw('defense-history')
    click(440,240)
    resume(14,1)
    assert not r(u,s+968)
    click(552,96)
    click(460,150)
    resume(14,0,2)
    assert r(u,s+968)==6 and r(u,s+972)==r(u,HOURS)//24+7
    assert r(u,CASH[0])==before-300000 and not u.data['battles']
    # Once recovered, the identical row cannot re-arm another operation.
    for off in (968,972,1304,1312,3412):
        w(u,s+off,0)
    click(552,96)
    click(460,150)
    assert r(u,dlg+0x28) and not r(u,s+968)
    click(552,96)
    key(ord('3'))
    assert selection()==(2,63)
    click(430,270)
    resume(10,0)
    assert r(u,CASH[0])==before-600000
    draw('headquarters')
    record(63,0,120,4,1,4)
    record(63,1,114,4,0x35,3)
    w(u,G+96*4,0)
    u.mem_write(s+4624,b'\x01')
    enemy=army(4)
    saved=(r(u,enemy),r(u,enemy+0x1c),r(u,tp(6)+0x50654+56))
    w(u,enemy,12)
    w(u,enemy+0x1c,20)
    w(u,tp(6)+0x50654+56,enemy)
    # Refresh blockers by selecting the same tab again.
    key(ord('3'))
    click(552,96)
    draw('headquarters-history')
    click(445,200)
    resume(14,-1)
    assert '해방' in str(u.data['selections'][-1]),u.data['selections'][-1]
    w(u,enemy,saved[0])
    w(u,enemy+0x1c,saved[1])
    w(u,tp(6)+0x50654+56,saved[2])
    w(u,G+96*4,1)
    click(552,96)
    click(445,200)
    assert r(u,dlg+0x28)
    key(27)
    print('PASS history: two reports, stale clicks, cancel, retake, liberation route, Esc')
    key(39)
    assert selection()==(2,65)
    click(49,54)
    assert selection()==(0,2)
    click(244,422)
    resume(8)
    assert '잔당' in u.data['texts'][-1][1]
    w(u,s+968,6)
    w(u,s+972,r(u,HOURS)//24+7)
    click(28,422)
    resume(7,2)
    assert selection()==(1,6) and not u.data['battles']
    key(27)
    resume(0,end=STOP_AT)
    assert u.reg_read(UC_X86_REG_ESP)==sp+8
    # With a stationed officer, dispatch a real siege from the map and check
    # that the battle gets control without another modal being opened over it.
    w(u,s+968,0)
    station(u,army(1),2)
    u.mem_map(0x1500000,0x60000)
    w(u,0x4880e8,0x1500000)
    w(u,0x1500000,278)
    w(u,0x1500004,0x1501000)
    w(u,0x1501000+14*0x4e4,15)
    u.data['answers']=[4,3,4,3]
    w(u,sp,STOP_AT)
    w(u,sp+4,PARENT)
    u.reg_write(UC_X86_REG_ESP,sp)
    u.emu_start(int(EX['we_city_services'],16),MODAL,count=3000000)
    assert u.reg_read(UC_X86_REG_EIP)==MODAL and u.reg_read(UC_X86_REG_ECX)==dlg
    frame=u.context_save()
    w(u,dlg+0x28,1)
    click(463,260)
    resume(10,0,end=STOP_AT)
    assert len(u.data['battles'])==1 and u.data['battles'][-1][1]==32*256+41
    assert r(u,s+392)==1
    print('PASS imperial atlas: map, input, cancel, defense, tactics, HQ, remnants, exit, siege')
    print('PASS atlas native paint and clipping at 672-byte pitch')


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',type=Path)
    simulate(parser.parse_args().preview)
