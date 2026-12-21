"""Exercise both native paint call sites and objective filtering."""
from test_patch import *
from world_event_state import BASE, CARDS, MAGIC
from world_events_patch import EVENT_CATALOG

PARENT=0x1000000
SURFACE=0x1010000
WORLD=0x1020000
ACTOR=0x1030000
TOWN=0x1040000
MANAGER=0x1050000
HEAD=0x1050100
NODES=0x1060000
FORMAT=0x1070000
PIXELS=0x1100000
FONT=0x1160000
ASCII_FONT=0x1180000


def font_data(number):
    fonts=next(e for e in pe.DIRECTORY_ENTRY_RESOURCE.entries if str(e.name)=='FONTS')
    data=next(e for e in fonts.directory.entries if e.id==number).directory.entries[0].data.struct
    return bytes(pe.get_data(data.OffsetToData,data.Size)[8:])


def draw(site, vtable, statuses=(), rework=0, modal=0, story=0, trip=None,
         clip=False, preview=None, mouse=None, hidden=False, child_table=None):
    u=setup()
    trace=[]
    background=bytes([52])*(640*480)
    u.mem_write(PIXELS,background)
    if child_table:
        head,node,child=0x10a0000,0x10a0010,0x10a0100
        for at,value in ((PARENT+0x20,head),(head,node),(node,head),(node+8,child),(child,child_table)):
            w(u,at,value)
    u.mem_write(FONT,font_data(128))
    u.mem_write(ASCII_FONT,font_data(127))
    for offset,value in ((4,1),(12,2),(16,1),(20,FONT),(24,ASCII_FONT),
                         (28,12),(32,12),(36,6),(40,12),
                         (0x50,PIXELS),(0x54,0),(0x58,0),(0x5c,615 if clip else 639),
                         (0x60,479),(0x6c,640)):
        w(u,SURFACE+offset,value)
    w(u,0x48d398+4*4,story)
    if mouse:
        cursor=0x1090000
        x,y,enabled=mouse
        w(u,0x487738,cursor)
        w(u,cursor+4,enabled)
        w(u,cursor+0x18,x)
        w(u,cursor+0x1c,y)
        u.mem_write(cursor+0x20,bytes(range(1,17)))
        w(u,PARENT+4,4)
        w(u,PARENT+8,9)
    for at,val in ((PARENT,vtable),(PARENT+0xc,640),(PARENT+0x10,480),
                   (PARENT+0x14,SURFACE),(SURFACE+0x80,0x91),(0x48c3d8,WORLD),
                   (WORLD+0x23c,ACTOR),(ACTOR+0x7c,TOWN),(TOWN+4,47),
                   (0x48d394,MANAGER),(MANAGER+4,HEAD),(MANAGER+8,len(statuses)),
                   (HEAD,NODES if statuses else HEAD),(0x46019c,FORMAT),(0x4880e0,modal)):
        w(u,at,val)
    u.mem_write(TOWN+0x14,'렛샴'.encode('cp949')+b'\0')
    for i,status in enumerate(statuses):
        node=NODES+i*0x200
        w(u,node,node+0x200 if i+1<len(statuses) else HEAD)
        w(u,node+8,status)
        w(u,node+12,i%2)
        w(u,node+24,47)
        u.mem_write(node+36,'보석지팡이'.encode('cp949')+b'\0')
    if rework:
        event=next(i for i,e in enumerate(EVENT_CATALOG) if e['goal']['type']=='visit')
        w(u,BASE,MAGIC)
        if trip is not None:
            event=trip
            w(u,CARDS+28,(1<<28)|(1<<19))
        w(u,CARDS,event | (rework<<16))
        w(u,CARDS+8,47)

    def string(ptr):
        return bytes(u.mem_read(ptr,104)).split(b'\0',1)[0].decode('cp949')

    def boundary(uc,pc,_size,_ctx):
        sp=u.reg_read(UC_X86_REG_ESP)
        if pc==FORMAT:
            dest=r(u,sp+4)
            fmt=string(r(u,sp+8))
            args=[]
            for i, spec in enumerate(fmt.split('%')[1:]):
                value=r(u,sp+12+i*4)
                args.append(string(value) if spec[0]=='s' else value)
            result=(fmt % tuple(args)).encode('cp949')
            u.mem_write(dest,result+b'\0')
            u.reg_write(UC_X86_REG_EAX,len(result))
            ret(u)
        elif pc in (0x403a70,0x403a90,0x413c20):
            trace.append(pc)
            ret(u)
        elif pc==0x403f90:
            raise AssertionError('Do not draw outside the locked HUD area')
        elif pc==0x403bd0:
            assert u.reg_read(UC_X86_REG_ECX)!=SURFACE
            trace.append(string(r(u,sp+12)))
            # Let the actual native glyph drawing instructions execute.
    u.hook_add(UC_HOOK_CODE,boundary)
    u.reg_write(UC_X86_REG_ECX,PARENT)
    sp=u.reg_read(UC_X86_REG_ESP)
    flags=u.reg_read(UC_X86_REG_EFLAGS)
    quests_before=bytes(u.mem_read(MANAGER,0x4000))
    cards_before=bytes(u.mem_read(BASE,216))
    u.emu_start(site,site+5,count=1000000)
    assert u.reg_read(UC_X86_REG_EIP)==site+5 and u.reg_read(UC_X86_REG_ESP)==sp
    assert u.reg_read(UC_X86_REG_ECX)==PARENT and u.reg_read(UC_X86_REG_EFLAGS)==flags
    assert r(u,SURFACE+0x80)==0x91
    assert bytes(u.mem_read(MANAGER,0x4000))==quests_before and bytes(u.mem_read(BASE,216))==cards_before
    pixels=bytes(u.mem_read(PIXELS,640*480))
    changed=[(i%640,i//640,value) for i,value in enumerate(pixels) if value!=52]
    if clip or modal or hidden:
        assert pixels==background
    else:
        assert trace[:3]==[0x403a70,'F8','작전 수첩'] and trace[-2:]==[0x403a90,0x413c20]
        rows=[item for item in trace[3:-2] if not item.startswith('+')]
        assert len(rows)<=4 and all(len(item.encode('cp949'))<=28 for item in rows)
        assert all(440<=x<632 and 24<=y<44+17*len(rows) for x,y,_ in changed)
        assert {0xf2,0xd2,0xd0,0x5e}<={value for _,_,value in changed}
        assert len(changed)<=192*(20+17*len(rows))
        if not rows:assert len(changed)==88*20
        for i,item in enumerate(rows):
            start=44+i*17
            row={value for x,y,value in changed if start<=y<start+17}
            assert 0xa0 in row
            color=0x7d if item.startswith('탈환') else 0xd2 if item.startswith('수송') else 0x6b if item.startswith('구조') else 0x20
            assert color in row
        if preview:
            from PIL import Image
            image=Image.frombytes('P',(640,480),pixels)
            image.putpalette((ROOT/'extracted/Data.pak/steel.pal').read_bytes()[:768])
            image.save(preview,transparency=52)
    return trace


import test_command_ui as commands
dialog=commands.fixture()
commands.menu(dialog,1,*commands.MENUS[1])
for site,vtable in ((0x42ef09,0x462738),(0x41bdb7,0x461954)):
    idle=[0x403a70,'F8','작전 수첩',0x403a90,0x413c20]
    assert draw(site,vtable,(0,1,3),1)==idle
    assert draw(site,vtable,child_table=0x460c48)==idle
    assert draw(site,vtable,child_table=r(dialog,commands.SEL),hidden=True)==[0x413c20]
    assert draw(site,vtable,(2,),clip=True)==[0x403a70,0x403a90,0x413c20]
    for x,y in ((548,33),(635,52),(590,44)):
        assert draw(site,vtable,mouse=(x,y,1),hidden=True)==[0x413c20]
    for mouse in ((547,33,1),(548,32,1),(636,52,1),(635,53,1),(590,44,0)):
        assert draw(site,vtable,mouse=mouse)==idle
    assert draw(site,vtable,(2,),mouse=(612,66,1),hidden=True)==[0x413c20]
    assert draw(site,vtable,(2,2),2,1)==[0x413c20]
    assert draw(site,vtable,(2,),2)[3:5]==['탈환 렛샴','방문 렛샴']
    assert draw(site,vtable,(2,),2,mouse=(350,218,1))[3:5]==['탈환 렛샴','방문 렛샴']
    shown=draw(site,vtable,(2,2,2,2,2,2))
    assert shown==[0x403a70,'F8','작전 수첩','+2','탈환 렛샴','수송 렛샴',
                   '탈환 렛샴','수송 렛샴',0x403a90,0x413c20]
    assert draw(site,vtable,(),3)==idle
    for trip,line in ((0,'철40 렛샴'),(1,'5mm 권총 렛샴'),(3,'포룸 귀환 창고'),(39,'현장 렛샴')):
        assert draw(site,vtable,rework=2,trip=trip)[3]==line
    assert draw(site,vtable,story=1)[3:4]==['구조 후 포룸 대화 대기']
    assert draw(site,vtable,story=10)==idle
if __name__=='__main__' and '--preview' in sys.argv:
    draw(0x41bdb7,0x461954,(2,2),2,story=1,trip=3,preview=sys.argv[sys.argv.index('--preview')+1])
print('PASS native CP949 raster, F8 prompt, category icons, clipping, overflow and unchanged game state')

