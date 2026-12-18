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


def draw(site, vtable, statuses=(), rework=0, modal=0, story=0, trip=None):
    u=setup()
    trace=[]
    background=bytes([52])*(640*480)
    u.mem_write(PIXELS,background)
    glyph=bytes([0x7e,0x70])*14
    u.mem_write(FONT,glyph*3600)
    u.mem_write(ASCII_FONT,bytes([0x78])*14*128)
    for offset,value in ((4,1),(12,2),(16,1),(20,FONT),(24,ASCII_FONT),
                         (28,12),(32,14),(36,6),(40,14),
                         (0x50,PIXELS),(0x54,0),(0x58,0),(0x5c,639),
                         (0x60,479),(0x6c,640)):
        w(u,SURFACE+offset,value)
    w(u,0x48d398+4*4,story)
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
            raise AssertionError('Background must remain transparent')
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
    u.emu_start(site,site+5,count=500000)
    assert u.reg_read(UC_X86_REG_EIP)==site+5 and u.reg_read(UC_X86_REG_ESP)==sp
    assert u.reg_read(UC_X86_REG_ECX)==PARENT and u.reg_read(UC_X86_REG_EFLAGS)==flags
    assert r(u,SURFACE+0x80)==0x91
    assert bytes(u.mem_read(MANAGER,0x4000))==quests_before and bytes(u.mem_read(BASE,216))==cards_before
    pixels=bytes(u.mem_read(PIXELS,640*480))
    changed=[(i%640,i//640,value) for i,value in enumerate(pixels) if value!=52]
    if any(isinstance(row,str) for row in trace):
        assert changed and {value for _,_,value in changed}=={0,0xa0}
        assert all(450<x<637 and 24<=y<113 for x,y,_ in changed)
        rows=sum(isinstance(row,str) for row in trace)
        for i in range(rows):
            start=24+i*18
            assert sum(any(y==start+j and value==0xa0 for _,y,value in changed)
                       for j in range(14))==14
            assert all(y!=start+15 for _,y,_ in changed)
        assert len(changed)<5000 and pixels[30*640+454]==52
    else:
        assert pixels==background
    return trace


for site,vtable in ((0x42ef09,0x462738),(0x41bdb7,0x461954)):
    assert draw(site,vtable,(0,1,3),1)==[0x413c20]
    assert draw(site,vtable,(2,2),2,1)==[0x413c20]
    assert draw(site,vtable,(2,),2)[1:3]==['탈환 렛샴','방문 렛샴']
    shown=draw(site,vtable,(2,2,2,2,2,2))
    assert shown==[0x403a70,'탈환 렛샴','수송 렛샴',
                   '탈환 렛샴','수송 렛샴','+2',0x403a90,0x413c20]
    assert draw(site,vtable,(),3)==[0x413c20]
    for trip,line in ((0,'철40 렛샴'),(1,'5mm 권총 렛샴'),(3,'포룸 귀환 창고'),(39,'현장 렛샴')):
        assert draw(site,vtable,rework=2,trip=trip)[1]==line
    assert draw(site,vtable,story=1)[1:2]==['구조 후 포룸 대화 대기']
    assert draw(site,vtable,story=10)==[0x413c20]
print('PASS native font raster and pixel transparency; right alignment, brief CP949 text and unchanged game state')

