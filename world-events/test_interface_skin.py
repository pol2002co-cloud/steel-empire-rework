"""Independently compare display structures and all frame masks against the base game."""
from archive import *
from interface_skin import SCENE_FILES,MAP_UI
import struct,pefile,hashlib,re,json
def assets(b,names):
 d={}
 for n,flag,pos,sz,raw in entries(b):
  if n not in names:continue
  assert n not in d and pos+sz<=len(b)
  d[n]=bytes(decode(b[pos:pos+sz]) if flag else b[pos:pos+sz])
  assert len(d[n])==raw
 return d
def resources(b):
 pe=pefile.PE(data=b)
 return {e.id:pe.get_data(e.directory.entries[0].data.struct.OffsetToData,e.directory.entries[0].data.struct.Size)
    for t in pe.DIRECTORY_ENTRY_RESOURCE.entries if str(t.name)=='SPRITE' for e in t.directory.entries}
def check(old,new):
 assert len(old)==len(new) and old[:8]==new[:8] and old[:4]==b'_RLE'
 total=int.from_bytes(old[4:8],'little')
 offsets=struct.unpack_from('<'+'I'*total,old,8)
 assert old[:8+4*total]==new[:8+4*total]
 changed=0
 for i,o in enumerate(offsets):
  o+=8
  w,h=struct.unpack_from('<II',old,o)
  assert new[o:o+16+h*4]==old[o:o+16+h*4]
  count=0
  for y in range(h):
   j=o+16+4*y
   j+=int.from_bytes(old[j:j+4],'little')
   x=0
   while old[j]>1:
    code=old[j];n=code&63
    assert code==new[j] and code>>6 in (1,2) and n>0
    j+=1
    if code>>6==2:
     count+=old[j:j+n]!=new[j:j+n]
     j+=n
    x+=n
   assert new[j]==old[j]==int(y==h-1) and x<=w
  changed+=int(count!=0)
 return total,changed
m=json.loads(Path("manifest.json").read_text('utf8'))
new=Path('package/SteelEmpire.exe').read_bytes()
assert hashlib.sha256(new).hexdigest()==m['output_sha256']
old=next(b for p in (SRC/'ReworkBackups').glob('*/SteelEmpire.exe') if hashlib.sha256(b:=p.read_bytes()).hexdigest()==m['source_sha256'])
ui=resources(new)
for id,r in resources(old).items():
 n,c=check(r,ui[id])
 assert n==m['ui']['sprites'][str(id)] and c>n*.9
 print('PASS PE sprites',id,c,'changed of',n)
names=SCENE_FILES|MAP_UI
new=assets(Path('package/patch104.pak').read_bytes(),names)
old={}
for arc in ('Bg','Data','MiniGame','Map'):old.update(assets((SRC/(arc+'.pak')).read_bytes(),names))
assert len(new)==32 and new.keys()==old.keys()==names==set(m['ui']['scenes'])
for n,d in old.items():
 t=new[n];assert len(d)==len(t) and d!=t,n
 if n in SCENE_FILES:check(d,t);continue
 assert t[:67]==d[:67]
 if n!='시작메뉴.map':assert t[307267:]==d[307267:]
 else:
  a=[x.start() for x in re.finditer(b'_RLE',d)]
  assert len(a)==4 and a==[x.start() for x in re.finditer(b'_RLE',t)]
  for off in a:assert check(d[off:],t[off:])==(11,11)
print('PASS 26 themed SPRs; 6 map menus; main menu 44 action frames; original dimensions and transparent runs preserved')
