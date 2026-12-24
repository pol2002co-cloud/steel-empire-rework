"""Full game editions: clean original files + the published patch installer. Usage: build_full_game.py hd|normal"""
import hashlib,json,os,shutil,subprocess,sys,zipfile
from pathlib import Path
from build_patch_release import ROOT,GAME,VERSION,VERSION_TAG
hd=sys.argv[1]=='hd'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
top='SteelEmpire-Rework';work=ROOT/f'full-{VERSION_TAG}-{sys.argv[1]}';g=work/top
g.mkdir(parents=True) # stop if an earlier run is still there
bundle=work/'installer'
with zipfile.ZipFile(ROOT/f'assets-{VERSION_TAG}'/f'SteelEmpire-Rework-v{VERSION}-{"HD" if hd else "PatchOnly"}.zip') as z:z.extractall(bundle)
meta=json.loads((bundle/'patch-manifest.json').read_text('utf-8-sig'))
# Only files of the previously checked v0.18.7 full game, byte for byte. Saves, logs, tools and backups never enter.
PATCHED={'patch104.pak','ddraw.dll','ddraw.ini','ReworkCharacterTemplates.dat','QuestScenes.sqa','시작하기.txt'}
with zipfile.ZipFile(ROOT.parents[2]/'v0187-full-release/SteelEmpire-Rework-v0.18.7-FullGame.zip') as old:
 for i in old.infolist():
  rel=i.filename.split('/',1)[1]
  original=rel=='ReworkBackups/original/SteelEmpire.exe'
  if not original and (rel in PATCHED or not (rel.startswith(('Movie/','Mss/')) or rel=='README.txt' or rel.lower().endswith('.pak') or rel=='Mss32.dll')):continue
  data=old.read(i)
  if not original:assert data==(GAME/rel).read_bytes(),rel
  for t in ([rel,'SteelEmpire.exe'] if original else [rel]):
   (g/t).parent.mkdir(parents=True,exist_ok=True);(g/t).write_bytes(data)
assert sha(g/'SteelEmpire.exe')==meta['engine']['source_sha256']
env=os.environ.copy();env.pop('PSModulePath',None)
r=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(bundle/('Install-HD.ps1' if hd else 'Install-Patch.ps1')),'-GamePath',str(g)],env=env,capture_output=True,text=True,errors='replace')
assert r.returncode==0,r.stdout+r.stderr
shutil.copytree(bundle/'third-party',g/'third-party');shutil.copytree(bundle/'docs',g/'docs')
(g/'시작하기.txt').write_text(f'''강철제국 리워크 v{VERSION} 전체판 ({"HD" if hd else "일반"} 버전)

1. 압축을 모두 풉니다. 바탕 화면이나 C:\\Games처럼 쓰기가 되는 폴더를 고르세요. Program Files에는 풀지 마세요.
2. SteelReworkLauncher.exe를 실행하고 게임을 시작합니다.
3. 새 버전이 나오면 런처에서 [업데이트 확인]을 누르세요.

{"HD 원화가 들어 있습니다." if hd else "HD 원화는 런처의 HD 원화 버튼으로 더할 수 있습니다."}
이미 하던 저장을 옮기려면 예전 게임 폴더의 Steel0.Sav 같은 저장 파일을 복사해 넣으세요.
비공식 팬 패치이며 원작 게임의 권리는 원저작권자에게 있습니다.
문제 알리기: https://github.com/pol2002co-cloud/steel-empire-rework/issues
''',encoding='utf-8-sig')
out=ROOT/f'full-{VERSION_TAG}';out.mkdir(exist_ok=True)
dest=out/f'SteelEmpire-Rework-v{VERSION}-FullGame{"-HD" if hd else ""}.zip'
files=[p for p in sorted(g.rglob('*')) if p.is_file() and not (p.relative_to(g).parts[0]=='ReworkBackups' and p.relative_to(g).parts[1]!='original')]
names=[p.relative_to(g).as_posix() for p in files]
assert not [n for n in names if n.lower().endswith(('.sav','.log','.bak','.tmp','.dmp','.cfg')) or 'Backups/v' in n]
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in files:z.write(p,top+'/'+p.relative_to(g).as_posix(),zipfile.ZIP_STORED if p.suffix=='.movie' else None)
print(dest.name,dest.stat().st_size,len(files),sha(dest));print([n for n in names if '/' not in n])
