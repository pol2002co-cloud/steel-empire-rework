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
# No window surface here, so F8 falls back from the command board to its notebook.
for pc,n in ((0x412f40,0),(0x413080,12),(0x412fe0,0)):
    u.hook_add(UC_HOOK_CODE,lambda u,a,s,n:ret(u,n),n,begin=pc,end=pc)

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
    assert u.data['art_menus'][-1]==128
    assert all(any(key in label for label in office) for key in ('F6','F7','F8'))
    assert len(menus(kind,2))==1
    command=menus(kind,3,-1)[1]
    assert '포로' in command[2]
    assert menus(kind,1,4,-1)[2]==command
    assert '저장' in menus(kind,4,2,4)[2][3]
    assert '레이드' in menus(kind,1,3,3)[2][1]
    assert '상품 매입' in menus(kind,1,2,-1)[2][0]

# Verify the forward reference to the real F9 menu and the native journal.
for k,scene in ((5,126),(8,127),(13,127),(17,123),(18,123),(19,127),(20,125),(6,124)):
    menus(k,2)
    assert u.data['art_menus'][-1]==scene
w(u,s+24,3)
assert "정산 대기 1팀" in menus(20,2)[0][1]
assert "정산 대기 1팀" in menus(1,1,-1)[1][1]
w(u,s+24,0)
old=r(u,s+16)
w(u,s+16,(1<<18)|(((r(u,HOURS)//24+7)&2047)<<21))
assert "7일 남음" in menus(17,2)[0][1]
assert "7일 남음" in menus(1,1,-1)[1][0]
w(u,s+16,old)
w(u,s+620,2)
w(u,s+340,3)
w(u,s+344,25)
w(u,s+420,r(u,HOURS)//24+5)
overview=menus(1,1,-1)[1]
assert "운행 1팀" in overview[2] and "레이드 1곳" in overview[3],overview
for off in (620,340,344,420):w(u,s+off,0)

# Both office shortcuts show the same live queues and security state.
saved=bytes(u.mem_read(s,SAVE_BYTES))
today=r(u,HOURS)//24
for off,value in ((1272,1),(1284,1),(1288,2),(1296,1),(1300,5),(1328,1),
                  (1332,8|32),(968,3),(972,today+4),(428,today+10)):
    w(u,s+off,value)
u.mem_write(s+2360,bytes([2,3,0,0,0,0,1,5,0,0,0,0]))
u.mem_write(s+3416,bytes([1,1,5,0]))
snapshot=bytes(u.mem_read(s,SAVE_BYTES))
forum,desk=menus(1,1,4,-1)[1:]
assert desk==menus(1,3,-1)[1]
assert '군사' in forum[0] and '주점 영입 1명' in forum[3] and '방어 4일 남음' in forum[4]
assert '예약 5명' in desk[0] and '시설·자금 확인' in desk[0]
assert all(word in desk[1] for word in ('예약 10대','부품 1건','보류'))
assert '집중 공격 켬' in desk[2] and '도시3' in desk[3] and '4일 남음' in desk[3]
assert '자동 저장 켬' in desk[4]
assert all(len(label.encode('cp949'))<=44 for label in forum+desk)
assert bytes(u.mem_read(s,SAVE_BYTES))==snapshot
w(u,s+968,0)
w(u,s+1312,3)
forum,desk=menus(1,1,4,-1)[1:]
assert '탈환 필요' in forum[4] and '탈환 개시' in desk[3]
u.mem_write(s,saved)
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
u=ready()
w(u,PARENT+0x50,tp(1))
w(u,b+4,tp(1))
w(u,b+8,1)
assert start(u)
a=invoke(u,'ex_resolve',tp(1),0)
people=r(u,a+0x1c)
assert people>0 and f"{people}명" in menus(1,1,-1)[1][1]
print('PASS office levels 1-3, stock entry and cancel, F6/F7/F8 menus, F9 workshop, busy and remote guards')
