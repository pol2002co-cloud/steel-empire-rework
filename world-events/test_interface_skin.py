"""Independently compare display structures and all frame masks against the base game."""
from archive import *
from interface_skin import SCENE_FILES,MAP_UI
from inspect_ui29 import read
from test_forum_art import verify_map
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

def check_buttons(hud,continuation):
 panel,normal,active,*keys=read(hud)
 assert normal.size==active.size==(48,24) and normal.tobytes()!=active.tobytes()
 # Native controls at (544,8) and (525/579,30+17n). Ignore the panel's transparent top edge.
 plate=panel.crop((544,8,592,32)).tobytes()
 assert all(v==0 or v==u for v,u in zip(plate,normal.tobytes()))
 for button in (normal,active):
  assert button.crop((0,22,48,24)).getextrema()==(94,94)
 for i,key in enumerate(keys[:20]):
  left,top,right,bottom=key.getbbox()
  # The 32x32 source is centered in a 32x15 button, starting nine pixels above it.
  assert 0<=left<right<=32 and 9<=top<bottom<=24
  x=525+54*((i//2)%2);y=30+17*(i//4)
  assert panel.crop((x,y,x+32,y+14)).getextrema()==(94,94)
  # Both native glyph states must fit between the bevels, including HOME.
  assert panel.crop((x-1,y+2,x,y+14)).getextrema()==(154,154)
  assert panel.crop((x+32,y+2,x+33,y+14)).getextrema()==(95,95)
  assert panel.crop((x,y+14,x+32,y+15)).getextrema()==(91,91)
 page,*slots=read(continuation)
 for i in range(6):
  y=120+40*i
  assert page.crop((104,y,520,y+32)).tobytes()==slots[i].tobytes()
 assert page.crop((248,376,448,400)).tobytes()==slots[6].tobytes()
 print('PASS menu, ten shortcuts, six load slots and back button align with native controls')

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
check_buttons(ui[168],new['continue.spr'])
old={}
for arc in ('Bg','Data','MiniGame','Map'):old.update(assets((SRC/(arc+'.pak')).read_bytes(),names))
assert len(new)==37 and new.keys()==old.keys()==names==set(m['ui']['scenes'])
for n,d in old.items():
 t=new[n];assert len(d)==len(t) and d!=t,n
 if n in SCENE_FILES:check(d,t);continue
 verify_map(n,d,t)
print('PASS 26 themed SPRs; 11 maps; original dimensions, object records and transparent runs preserved')
