"""Run the F8 ship finder and check the native camera message."""
from struct import pack

from sea_routes import PORTS, berths, routes
from test_expedition_native import HOURS, PARENT, invoke, r, ready, state, w
from test_world_events_native import UC_HOOK_CODE, UC_X86_REG_ECX, UC_X86_REG_ESP, ret

u = ready()
fleet = state(u)+7256
camera = []


def pan(uc, pc, size, data):
    assert uc.reg_read(UC_X86_REG_ECX)==PARENT
    sp = uc.reg_read(UC_X86_REG_ESP)
    camera.append(tuple(r(uc,sp+i) for i in (4,8,12)))
    ret(uc,12)


def find(*answers):
    start = len(u.data['selections'])
    u.data.update(answers=[2,0,4,*answers], default_answer=-1)
    invoke(u,'we_router',PARENT)
    assert not u.data['answers']
    return u.data['selections'][start:]


u.hook_add(UC_HOOK_CODE,pan,begin=0x41c070,end=0x41c070)
assert find()[2][4]=='닫기'  # City view keeps its original menu.
w(u,PARENT,0x461954)
w(u,PARENT+0x38,0)
assert find()[2][4]=='닫기'
w(u,PARENT+0x38,0x13a6000)
u.mem_write(fleet,pack('<10I',1,1,0,2400,2472,1,100,0,0,0))
find(-1)
assert any('항구에서 선박' in text for _,text in u.data['texts'])
u.mem_write(fleet+136,pack('<10I',2,1,0,0,0,2,100,0,0,0))
u.mem_write(fleet+272,pack('<10I',3,1,27,2400,2472,3,100,0,0,0))
w(u,HOURS,2436)
w(u,HOURS-4,256)
w(u,HOURS+4,0)
before = bytes(u.mem_read(fleet,408))
pages = find(-1,-1)
assert all('선박' in pages[i][j] for i,j in enumerate((2,0,4)))
assert '2호선 / 정박' in pages[3][0] and '3호선 / 항해 중' in pages[3][1]
assert len(pages[3])==3 and not camera
find(0)
tile = list(berths())[0][0]
assert camera==[(0x1388,tile%240-10,tile//240-5)]
find(1)
lane = routes()[PORTS.index(27)-1]
t = lane[-1][1]//2
for (p,a),(q,b) in zip(lane,lane[1:]):
    if a<=t<=b:
        x,y = ((16+32*(c*(b-t)+d*(t-a))//(b-a))//32
               for c,d in ((p%240,q%240),(p//240,q//240)))
        break
assert len(camera)==2 and camera[-1]==(0x1388,x-10,y-5)
assert r(u,HOURS)==2436 and bytes(u.mem_read(fleet,408))==before
print('PASS F8 fleet finder, map-only menus, cancel, build exclusion, independent berth and open water camera')


def verify_viewport():
    """Apply the captured commands to the native camera and render our overlay."""
    from unicorn import UC_HOOK_MEM_READ
    from test_field_units import u, s, panel, camera as view, paint
    from test_world_events_native import STOP

    u.mem_map(0,4096)  # Win32 exception chain used by the native map handler.
    w(u,0,0xffffffff)
    u.mem_write(view+16,pack('<6I',640,320,240,270,32,32))
    u.mem_write(s+7256,before)
    for address,value in ((s+340,0),(s+460,255),(s+604,0),
                          (HOURS-4,256),(HOURS,2436),(HOURS+4,0)):
        w(u,address,value)
    # Stop once the new viewport is committed, before the game's terrain blit.
    for command,color in zip(camera,(209,32)):
        stop = u.hook_add(UC_HOOK_MEM_READ,lambda uc,*args: uc.emu_stop(),begin=view+8,end=view+8)
        sp = 0x13e0000
        u.mem_write(sp,pack('<4I',STOP,*command))
        u.reg_write(UC_X86_REG_ESP,sp)
        u.reg_write(UC_X86_REG_ECX,panel)
        u.emu_start(0x41c070,STOP,count=20000)
        u.hook_del(stop)
        assert (r(u,view+8),r(u,view+12))==(32*command[1],32*command[2])
        w(u,0,0xffffffff)
        # The fleet flag is just above the ship in the center 32x32 tile.
        frame = paint()
        assert any(bytes([color])*7 in frame[row*640+315:row*640+369] for row in range(134,166))


verify_viewport()
print('PASS native camera offsets and visible ship pennants for docked and sailing ships')
