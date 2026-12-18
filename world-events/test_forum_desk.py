"""Test the compiled city routes with the original menu / battle guards."""
from test_expedition_native import *

u=ready()
s=state(u)
home=tp(1)
b=0x13aa000
w(u,PARENT+0x50,home)
w(u,b+4,home)
w(u,b+8,1)
u.data['default_answer']=-1

def menus(kind,*answers):
    w(u,b+12,kind)
    u.data['answers']=list(answers)
    u.data['selections'].clear()
    assert invoke(u,'we_building_services',PARENT,b)==int(answers[0]!=0)
    assert not u.data['answers'] and not (r(u,G+82*4)&0x80000000)
    assert all(len(row)<=5 for row in u.data['selections'])
    return u.data['selections'][:]

for kind in (1,2,3):
    office=menus(kind,0)[0]
    assert all(any(key in label for label in office) for key in ('F6','F7','F8'))
    assert len(menus(kind,2))==1
    command=menus(kind,3,-1)[1]
    assert '포로' in command[2]
    assert menus(kind,1,4,-1)[2]==command
    assert '저장' in menus(kind,4,2,4)[2][3]
    assert '레이드' in menus(kind,1,3,3)[2][1]
    assert '일반 무역' in menus(kind,1,2,2)[2][0]

# Verify the forward reference to the real F9 menu and the native journal.
calls=[]
def endpoint(v,pc,size,data):
    assert r(v,v.reg_read(UC_X86_REG_ESP)+4)==PARENT
    calls.append(pc)
    ret(v,4)
targets=[int(manifest[k]['main'],16) for k in ('campaign','event_journal')]
for address in targets:u.hook_add(UC_HOOK_CODE,endpoint,begin=address,end=address)
menus(19,3)
menus(1,4,0)
assert calls==targets

u.data['selections'].clear()
assert invoke(u,'we_forum_command',PARENT)
assert u.data['selections']==[command]
w(u,b+12,1)
for addr,val in [(PARENT+0x50,tp(2)),(G+19*4,1),(G+82*4,0x80000000),(0x4880e0,1)]:
    old=r(u,addr)
    w(u,addr,val)
    assert not invoke(u,'we_forum_command',PARENT)
    assert not invoke(u,'we_building_services',PARENT,b)
    w(u,addr,old)
assert u.data['selections']==[command]
print('PASS office levels 1-3, stock entry and cancel, F6/F7/F8 menus, F9 workshop, busy and remote guards')
