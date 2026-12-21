"""Integrated kingdom battles, with the real battle factory and board."""
import sys
sys.argv.append('--integrated')
from test_ruin_guardian_actions import *
# Distinct field and stationed contexts. Story garrisons have their own tests.
fronts=((63,95,(25,22,21)),(65,74,(33,25,36)),(66,70,(24,34,37)),
        (67,82,(34,26,36)),(69,90,(35,28,30)),(71,86,(27,37,38)),
        (2,55,(32,33,34)),(7,60,(33,34,36)),(16,62,(40,34,37)),
        (19,70,(34,36,38)),(31,72,(33,37,38)),(46,78,(34,36,39)),
        (53,88,(36,38,39)),(57,84,(34,37,39)))
def battle(capital,profile,level,moving):
 u=guardian_fixture()
 w(u,TOWN+4,1 if moving else capital)
 w(u,TOWN+0x50654,0 if moving else ARMY)
 if moving:
  w(u,ARMY+4,TOWN)
  w(u,ARMY+8,0)
 w(u,TOWN+0xa0,HERO)
 assert call(u,'battle',ARMY,profile*256+level)==1
 b=u.frames[0];a=r(u,b+0x50)
 assert r(u,b+0x48)==TOWN and r(u,b+0x4c)==ARMY
 model=board(u,b)
 enemy=[x for x in model if x[1]==a]
 assert len(enemy)>0 and len(people(u,a))==len(enemy)
 assert all(r(u,p+0x48)==level for p in people(u,a))
 assert r(u,TOWN+0xa0)==HERO
 print('PASS',capital,profile,level,len(enemy),'march' if moving else 'stationed')
for capital,maximum,series in fronts:
 for stage,profile in enumerate(series):battle(capital,profile,maximum-14+stage*7,True)
 if capital<63:battle(capital,series[-1],maximum,False)
