"""Exercise the Forum defeat event, scene queue, city cleanup and fade-in."""
from test_patch import (setup, r, w, ret, UC_HOOK_CODE, UC_X86_REG_EIP,
                        UC_X86_REG_ECX, UC_X86_REG_EAX, UC_X86_REG_ESP,
                        UC_X86_REG_ESI)
from unicorn import UcError

MGR, END, TOWN, TITLE = 0x1000000, 0x1010000, 0x1020000, 0x1030000
BUFFER, MAP, STOP = 0x1040000, 0x1050000, 0x13ff000

def transition(stack, ready=False, missing=None):
    u=setup()
    u.mem_map(0,4096)  # the original city function uses fs:[0] for SEH
    w(u,0x48cc1c,MGR)
    w(u,0x469390,0)  # black frame after the preceding fade-out
    world=MAP+0x600
    w(u,world,world+16)
    w(u,world+16,STOP+12)
    w(u,world+16+0x20,STOP+16)
    event=MAP+0x800
    w(u,event,3)
    w(u,event+4,1)  # Forum occupied
    notices=[]
    w(u,TOWN,0x462738)
    w(u,TOWN+0x50,MAP+0x100)
    head=MAP+0x300
    w(u,TOWN+0x48,head)
    w(u,head,head)
    w(u,head+4,head)
    w(u,0x476fd8,MAP+0x500)
    w(u,MAP+0x500,MAP+0x510)
    w(u,MAP+0x51c,STOP+8)
    w(u,TITLE,0x4633b0)
    if ready or missing=='layer':w(u,TOWN+0x38,MAP)
    if ready or missing=='camera':w(u,TOWN+0x34,MAP+0x80)
    w(u,MGR+0x10,world)
    w(u,MGR+0x40,len(stack))
    w(u,MGR+0x28,BUFFER)
    w(u,MGR+0x2c,BUFFER+4096)
    w(u,MGR+0x30,BUFFER+2048+4*len(stack))
    w(u,MGR+0x34,BUFFER+5000)
    w(u,BUFFER+5000,BUFFER)
    for i,a in enumerate(stack):w(u,BUFFER+2048+4*i,a)
    freed=[]
    def step(u,pc,n,data):
        def answer(value=0,args=0):
            u.reg_write(UC_X86_REG_EAX,value)
            ret(u,args)
        if pc in (0x405960,0x406370,0x405b40,0x413760):answer(0,4)
        elif pc in (0x444da0,0x4037f0,0x413bf0,0x407530,0x402790,0x405370,STOP+8):answer()
        elif pc==0x442a20:
            ptr=r(u,u.reg_read(UC_X86_REG_ESP)+4)
            notices.append(bytes(u.mem_read(ptr,64)).split(b'\0')[0].decode('cp949'))
            answer(0,12)
        elif pc==0x450452:
            size=r(u,u.reg_read(UC_X86_REG_ESP)+4)
            answer(END if size==0xb8 else END+0x800)
        elif pc==STOP+12:answer(0,4)
        elif pc==STOP+16:answer()
        elif pc in (0x41b61f,0x444c20):u.emu_stop() # hand off to movie player
        elif pc==0x4500e6:
            obj=r(u,u.reg_read(UC_X86_REG_ESP)+4)
            if obj==TOWN:freed.append(obj)
            answer()
        elif pc==0x444bb0:
            freed.append(u.reg_read(UC_X86_REG_ECX))
            answer(0,4)
        elif pc==0x402a4e:
            assert u.reg_read(UC_X86_REG_ESI)==MAP,'invalid city camera at 0x402a4e'
            u.emu_stop()
        elif pc==0x445770:u.emu_stop()
    u.hook_add(UC_HOOK_CODE,step)
    def run(pc):
        w(u,0x13e0000,STOP)
        u.reg_write(UC_X86_REG_ESP,0x13e0000)
        u.reg_write(UC_X86_REG_ECX,MGR)
        try:u.emu_start(pc,STOP,count=100000)
        except UcError:
            print('frame failure',hex(u.reg_read(UC_X86_REG_EIP)))
            raise
        return u.reg_read(UC_X86_REG_EIP)
    u.reg_write(UC_X86_REG_EAX,event)
    u.reg_write(UC_X86_REG_ESI,world)
    assert run(0x41b5ba)==0x41b61f
    assert notices==['포룸이 점령당했습니다.']
    assert r(u,MGR+8)==6 and r(u,MGR+0x40)==len(stack)+1
    w(u,MGR+4,5)
    assert run(0x443c90)==0x444c20
    assert r(u,MGR+0x10)==END and r(u,END)==0x46332c
    assert bytes(u.mem_read(END+0x50,32)).split(b'\0')[0].decode('cp949')=='게임오버.map'
    assert run(0x443c50)==STOP  # ExitFrame after the movie
    assert r(u,MGR+8)==8
    w(u,MGR+4,5)  # outgoing fade has completed
    last=run(0x443c90)
    assert last==(0x402a4e if ready else 0x445770 if TITLE in stack else STOP),hex(last)
    live=TOWN if ready else TITLE if TITLE in stack else 0
    assert r(u,MGR+0x10)==live
    assert not r(u,MGR+0x40)
    if TOWN in stack and not ready:
        assert not any(r(u,TOWN+offset) for offset in (0x34,0x38,0x48))
    assert freed==[END]+([TOWN] if TOWN in stack and not ready else []),freed

transition([TITLE,TOWN])
transition([TITLE])
transition([TOWN])
transition([TITLE,TOWN],missing='camera')
transition([TITLE,TOWN],missing='layer')
transition([TOWN],True)
print('PASS Forum fall message and game-over queue, cleanup of incomplete cities, title or clean exit, healthy city fade')

