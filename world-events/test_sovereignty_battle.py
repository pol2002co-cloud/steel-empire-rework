"""Integrated kingdom battles, with the real battle factory and board."""
import sys
sys.argv.append('--integrated')
from test_ruin_guardian_actions import *
for capital,profile,level in ((2,32,45),(7,33,50),(16,40,52),(19,34,60),(31,37,62),(46,36,68),(53,38,78),(57,37,74)):
 u=guardian_fixture()
 w(u,TOWN+4,capital)
 w(u,TOWN+0x50654,ARMY)
 w(u,TOWN+0xa0,HERO)
 assert call(u,'battle',ARMY,profile*256+level)==1
 b=u.frames[0];a=r(u,b+0x50)
 assert r(u,b+0x48)==TOWN and r(u,b+0x4c)==ARMY
 model=board(u,b)
 enemy=[x for x in model if x[1]==a]
 assert len(enemy)>0 and len(people(u,a))==len(enemy)
 assert all(r(u,p+0x48)==level for p in people(u,a))
 assert r(u,TOWN+0xa0)==HERO
 print('PASS',capital,profile,level,len(enemy))
