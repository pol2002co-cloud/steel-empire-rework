"""Private build: no original game bytes or decoded assets enter the output tree."""
from pathlib import Path
import os, base64, hashlib, json, shutil, struct, subprocess, sys, zipfile
ROOT=Path(__file__).resolve().parent
WORK=ROOT.parents[1]/'steel-rework'
GAME=Path('C:/Games/DGGL/EoSteel_Win')
VERSION='0.30.1'
GAMEPLAY_VERSION='0.30.1'
PREVIOUS_TAG='v0300'
VERSION_TAG='v'+VERSION.replace('.','')
OUT=ROOT/('output-'+VERSION_TAG)
OFFICER_GUIDE='전투배속·전승·지휘관-v01816.txt'
RAID_GUIDE='전승과-레이드-플레이가이드.md'
FIELD_GUIDE='작전-수첩-v0182-변경안내.md'
VISUAL_GUIDE='현장-그림안내-v0184.md'
WORLD_GUIDE='연간행사·전설설계도-v0170-사용법.txt'
OWN_CS_SOURCES=('SaveModel.cs','Editor.cs','EquipmentModel.cs','EquipmentEditor.cs','UpdateLauncher.cs','Hangar.cs','HangarLogic.cs','LauncherIcon.cs','HangarTests.cs','UpdaterTests.cs')
WORLD_EVENT_SOURCES=('event_decode.py','test_native_vehicle_shops.py','field_notebook.c','field_interface_patch.py','tavern_upgrade_patch.py','test_field_notebook.py','objectives_overlay.c','research_icons.py','research_sprite_sheet.png','quest_milestone_atlas.png','infantry_auto_equip.py','test_infantry_auto_equip.py','test_equipment_recovery.py','legend_combat_art.py','prepare_legend_combat_art.py','test_objectives_overlay.py','test_legend_combat_art.py','world_event_catalog.py','world_event_simple_catalog.py','world_event_state.py','world_event_actions.py','world_event_compile.py','world_events_patch.py','world_event_native.c','test_world_event_catalog.py','test_world_event_simple_catalog.py','test_world_event_simple.py','test_goal_occupation.py','test_world_event_state.py','test_world_event_actions.py','test_world_event_compile.py','test_world_events_patch.py','test_world_events_native.py','test_world_event_integration.py','world_tour_actions.py','test_world_tour_actions.py','test_world_tour.py','test_world_event_notifications.py','world_event_dispatch.py','test_world_event_dispatch.py','test_world_event_queue.py','retraining_notice_patch.py','test_retraining_notice.py','expedition_actions.py','expedition_storage.py','expedition_storage.h','expedition_native.c','expedition_catalog.py','ruin_visits.py','test_expedition_actions.py','test_expedition_storage.py','test_expedition_catalog.py','test_ruin_visits.py','test_expedition_native.py','test_expedition_save.py','test_expedition_reset.py','test_ruin_random.py','test_quest_usability.py','test_expedition_usability.py','test_expedition_auto.py','ruin_guardians.py','test_ruin_guardians.py','test_ruin_guardian_actions.py','quest_encounters.py','quest_encounters.c','test_quest_encounters.py','quest_art.py','quest_art_atlas.png','test_quest_art.py','test_quest_variety.py','seasonal_rewards_patch.py','legend_machines.py','legend_machine_atlas.png','test_monthly_world.py','test_monthly_rewards.py','test_legend_machines.py','test_legend_blueprints.py','xp_share_patch.py','campaign_patch.py')
WORLD_EVENT_SOURCES+=(
 'legacy_combat.c','legacy_combat_patch.py','officer_contracts.c','officer_art.py','officer_portraits.png','test_officer_legacy.py',
 'raid_legacy.c','eclipse_raid.png','prepare_eclipse_art.py','test_raid_legacy.py',
 'field_operations_atlas.png','boss_profiles_atlas.png','event_journal_patch.py',
 'deputy_support_patch.py','test_deputy_support.py','test_speed_hud_caranto.py','battle_speed_patch.py','test_battle_speed.py','victory_cheat_patch.py','test_caranto_arrival.py','test_event_journal.py','test_boss_reassign.py','test_campaign.py',
 'test_v184_events.py','test_v184_ops.py','test_v184_notebook.py',
)
WORLD_EVENT_SOURCES=tuple(dict.fromkeys((*WORLD_EVENT_SOURCES,
 'command.c','dominion.c','frontier.c','hero_council.c','march.c','quest_encounters.c','sovereignty.c',
 'interface_skin.py','test_hero_council.py','test_hero_council_edges.py','test_hero_council_save.py',
 'test_sovereignty.py','test_sovereignty_battle.py','test_sovereignty_save.py','test_interface_skin.py',
 'test_march.py','test_march_contact.py','test_command.py','samurai_native.py','test_samurai_native.py')))
CSC=Path('C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe')
sys.path.insert(0,str(WORK))
from archive import entries,decode

WORLD_EVENT_SOURCES+=('field_sprites.py','test_prison_roaming.py','test_inn_release.py','test_field_units.py','test_forum_desk.py','test_profiles.py','test_roads25.py','test_operations.py','test_edition.py','test_frontier.py','test_simulation.py','test_issue2.py','dialog_withdrawal.py','test_city_attack.py','tavern_safety.py','test_tavern_bartender.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def text(p,t):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t,encoding='utf-8-sig')
def delta(a,b):
 assert len(b)>=len(a)
 runs=[];i=0
 while i<len(a):
  if a[i]==b[i]:i+=1;continue
  start=i
  while i<len(a) and a[i]!=b[i]:i+=1
  runs.append([start,base64.b64encode(bytes(x^y for x,y in zip(a[start:i],b[start:i]))).decode()])
 return dict(source_sha256=sha(a),target_sha256=sha(b),length=len(b),xor=runs,append=base64.b64encode(b[len(a):]).decode())
def unpack(pak):
 return {n:decode(pak[o:o+s]) if f else pak[o:o+s] for n,f,o,s,r in entries(pak)}
def build():
 OUT.mkdir(exist_ok=True);(OUT/'payload').mkdir(exist_ok=True)
 meta=json.loads((WORK/'manifest.json').read_text(encoding='utf-8'))
 original=next(p.read_bytes() for p in (GAME/'ReworkBackups').rglob('SteelEmpire.exe') if sha(p.read_bytes())==meta['source_sha256'])
 engine=(WORK/'package/SteelEmpire.exe').read_bytes();assert sha(engine)==meta['output_sha256']
 pak=(WORK/'package/patch104.pak').read_bytes();updated=unpack(pak)
 archives={};patches=[];chunks=bytearray()
 # Keep the manifest small enough for old launchers. patch.delta contains
 # bytewise differences only. Each input, output and the stream are checked.
 index={}
 for arc in ('Data.pak','patch102.pak','Bg.pak','MiniGame.pak','Map.pak'):
  raw=(GAME/arc).read_bytes()
  for n,fl,pos,length,size in entries(raw):
   if n not in updated or n in index:continue
   if n.endswith('.cmp') and arc!='patch102.pak':continue
   archives[arc]=sha(raw)
   index[n]=(arc,bytes(decode(raw[pos:pos+length]) if fl else raw[pos:pos+length]))
 for name,b in updated.items():
  archive,source=index[name]
  at=shift=0
  if name in ('portrait.spr','item.spr','figure.spr'):
   assert source[:4]==b[:4]==b'_RLE'
   count=struct.unpack_from('<I',source,4)[0]
   at=8+count*4;shift=(struct.unpack_from('<I',b,4)[0]-count)*4
   assert shift>=0
  baseline=source[:at]+bytes(shift)+source[at:]
  assert len(b)>=len(baseline)
  change=dict(source_sha256=sha(source),target_sha256=sha(b),length=len(b),offset=len(chunks),insert_at=at,insert_length=shift)
  chunks.extend(x^y for x,y in zip(baseline.ljust(len(b),b'\0'),b))
  patches.append(dict(name=name,archive=archive,delta=change))
 (OUT/'patch.delta').write_bytes(chunks)
 previous=json.loads((ROOT/('output-'+PREVIOUS_TAG)/'patch-manifest.json').read_text(encoding='utf-8-sig'))
 # Local pre-release with prestige and the first two reprisal variants.
 support=sorted({'d64899e1cd654632c767c88a88e12f1b09658e3f6dc6e6f26ffc2eb94fecbfe0','ae85806beb2967d5b08283cdf6173d5afa1f8967d5d9640b639c848c76907fa3',previous['engine']['target_sha256'],*previous['supported_executable_hashes'],meta['source_sha256'],meta['output_sha256'],*[sha(p.read_bytes()) for p in WORK.glob('SteelEmpire-v*.exe')]})
 assert 'CurrentVersion="'+VERSION+'"' in (WORK/'launcher/UpdateLauncher.cs').read_text(encoding='utf-8-sig')
 subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(WORK/'launcher/build.ps1'),'-Release','-Test']+
                (['-CoffeeQr',os.environ['STEEL_RELEASE_QR']] if os.environ.get('STEEL_RELEASE_QR') else []),check=True)
 payload=['SteelRework.exe','SteelRework169.exe','SteelReworkQHD.exe','ddraw.dll','ddraw.ini','SteelCharacterEditor-사용법.txt','SteelRework169-사용법.txt']
 for name in payload:shutil.copy2(WORK/'package'/name,OUT/'payload'/name)
 for folder,names in [(WORK/'launcher',['SteelReworkLauncher.exe','SteelReworkLauncher-사용법.txt']),
                      (WORK/'editor',['SteelEquipmentEditor-사용법.txt'])]:
  for name in names:
   shutil.copy2(folder/name,OUT/'payload'/name);payload.append(name)
 shutil.copy2(WORK/'editor/SteelCharacterEditor-사용법.txt',OUT/'payload/SteelCharacterEditor-사용법.txt')
 for name in (WORLD_GUIDE,'QuestScenes.sqa'):
  shutil.copy2(WORK/name,OUT/'payload'/name);payload.append(name)
 # Read the actual compiled const, not only the source version.
 probe="""$ErrorActionPreference='Stop'
$a=[Reflection.Assembly]::ReflectionOnlyLoadFrom((Resolve-Path -LiteralPath $env:STEEL_VERIFY_LAUNCHER).Path)
$t=$a.GetType('UpdatePackage',$true)
$v=$t.GetField('CurrentVersion').GetRawConstantValue()
if($v -ne $env:STEEL_VERIFY_TAG){throw "Embedded launcher $v does not match $env:STEEL_VERIFY_TAG"}
"""
 subprocess.run(['powershell.exe','-NoProfile','-Command',probe],env=dict(os.environ,STEEL_VERIFY_TAG=VERSION,STEEL_VERIFY_LAUNCHER=str(OUT/'payload/SteelReworkLauncher.exe')),check=True)
 # The editor no longer embeds the copyrighted character template table.
 src=(WORK/'editor/SaveModel.cs').read_text(encoding='utf-8-sig')
 begin=src.index('   using(var stream=typeof(SaveModel).Assembly.GetManifestResourceStream("char.dat")){')
 end=src.index('   for(int o=0;',begin)
 src=src[:begin]+'''   string templatePath=System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"ReworkCharacterTemplates.dat");
   if(!File.Exists(templatePath))throw new InvalidDataException("원본 게임 폴더에 패치를 먼저 설치해 주세요. 인물 기준 데이터가 필요합니다.");
   templates=File.ReadAllBytes(templatePath);
   if(templates.Length!=96748)throw new InvalidDataException("인물 기준 데이터 길이가 다릅니다.");
'''+src[end:]
 template_hash=next(x['delta']['target_sha256'] for x in patches if x['name']=='char.dat')
 src=src.replace('   if(templates.Length!=96748)', '   using(var hash=SHA256.Create()){if(BitConverter.ToString(hash.ComputeHash(templates)).Replace("-","").ToLowerInvariant()!="'+template_hash+'")throw new InvalidDataException("인물 기준 데이터 검증에 실패했습니다. 패치를 다시 설치해 주세요.");}\n   if(templates.Length!=96748)')
 source=ROOT/('source-'+VERSION_TAG);source.mkdir(exist_ok=True)
 text(source/'SaveModel.cs',src);shutil.copy2(WORK/'editor/Editor.cs',source/'Editor.cs')
 for name in ['EquipmentModel.cs','EquipmentEditor.cs']:shutil.copy2(WORK/'editor'/name,source/name)
 for name in ('UpdateLauncher.cs','Hangar.cs','HangarLogic.cs','LauncherIcon.cs','HangarTests.cs','UpdaterTests.cs'):shutil.copy2(WORK/'launcher'/name,source/name)
 subprocess.run([str(CSC),'/nologo','/target:winexe','/platform:x86','/optimize+', '/out:'+str(OUT/'payload/SteelCharacterEditor.exe'),'/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.Core.dll',str(source/'SaveModel.cs'),str(source/'Editor.cs')],check=True)
 payload.append('SteelCharacterEditor.exe')
 subprocess.run([str(CSC),'/nologo','/target:winexe','/platform:x86','/optimize+', '/out:'+str(OUT/'payload/SteelEquipmentEditor.exe'),'/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.Core.dll',str(source/'SaveModel.cs'),str(source/'EquipmentModel.cs'),str(source/'EquipmentEditor.cs')],check=True)
 payload.append('SteelEquipmentEditor.exe')
 subprocess.run([str(CSC),'/nologo','/target:winexe','/platform:x86','/optimize+','/codepage:65001','/out:'+str(OUT/'payload/SteelRecovery.exe'),'/r:System.Windows.Forms.dll','/r:System.Drawing.dll',str(WORK/'SteelRecovery.cs')],check=True)
 payload.append('SteelRecovery.exe')
 manifest=dict(changes_sha256=sha(chunks),version=VERSION,gameplay_version=GAMEPLAY_VERSION,engine=delta(original,engine),archives=archives,entries=patches,pak_sha256=sha(pak),supported_executable_hashes=support,payload={n:sha((OUT/'payload'/n).read_bytes()) for n in payload})
 assert len(json.dumps(manifest,ensure_ascii=False,separators=(',',':')))<2097152, 'Previous launchers must be able to parse the manifest'
 text(OUT/'patch-manifest.json',json.dumps(manifest,ensure_ascii=False,separators=(',',':')))
 for name in ['Install-Patch.ps1','PatchEngine.cs']:text(OUT/name,(ROOT/name).read_text(encoding='utf-8-sig'))
 (OUT/'Install-Patch.cmd').write_text('@echo off\r\npowershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0Install-Patch.ps1"\r\npause\r\n',encoding='ascii')
 restore=(ROOT.parent/'Restore-Update.ps1').read_text(encoding='utf-8-sig').replace("'patch104.pak',","'patch104.pak','ReworkCharacterTemplates.dat','QuestScenes.sqa','"+WORLD_GUIDE+"',")
 restore=restore.replace("'patch104.pak',","'SteelRecovery.exe','patch104.pak',")
 restore=restore.replace("$ErrorActionPreference='Stop'", "$ErrorActionPreference='Stop'\nImport-Module (Join-Path $PSHOME 'Modules\\Microsoft.PowerShell.Utility\\Microsoft.PowerShell.Utility.psd1') -Force")
 text(OUT/'Restore-Patch.ps1',restore)
 third=OUT/'third-party';third.mkdir(exist_ok=True)
 shutil.copy2(ROOT.parent/'third-party/cnc-ddraw-LICENSE.txt',third/'cnc-ddraw-LICENSE.txt')
 text(OUT/'README.md',README)
 docs=OUT/'docs';docs.mkdir(exist_ok=True)
 for name in ['CHANGELOG.md','확장캠페인-v090-사용법.txt','보스-아군배치-수정-v091.txt','유적수호대-v0150-사용법.txt','퀘스트개편-v0160-사용법.txt']:
  body=((WORK if name in ('유적수호대-v0150-사용법.txt','퀘스트개편-v0160-사용법.txt') else ROOT.parent/'docs')/name).read_text(encoding='utf-8-sig')
  if name=='CHANGELOG.md':body=body.replace('과거 실행 파일 스냅샷은 소스 ZIP의 역사 자료이며 단독 교체용 설치 패키지가 아닙니다.','원본 실행 파일·게임 데이터·과거 실행 파일 스냅샷은 공개 배포하지 않습니다.')
  text(docs/name,body)
 shutil.copy2(WORK/WORLD_GUIDE,docs/WORLD_GUIDE)
 shutil.copy2(WORK/FIELD_GUIDE,docs/FIELD_GUIDE)
 shutil.copy2(WORK/VISUAL_GUIDE,docs/VISUAL_GUIDE)
 shutil.copy2(WORK/RAID_GUIDE,docs/RAID_GUIDE)
 shutil.copy2(WORK/OFFICER_GUIDE,docs/OFFICER_GUIDE)
 guides=['field-units-preview.png','포로와-영웅-가이드-v0290.md','국가점령-가이드-v0280.md','리워크-화면-v0290.png','launcher.png']
 for name in guides[:-1]:shutil.copy2(WORK/name,docs/name)
 shutil.copy2(WORK/'launcher/preview-100-0.png',docs/'launcher.png')
 # Strict allowlist: do not copy previous source bundles, extracted scripts, binaries or dumps.
 public=ROOT/('public-source-'+VERSION_TAG);public.mkdir(exist_ok=True)
 shutil.copy2(OUT/'README.md',public/'README.md')
 for name in ['PatchEngine.cs','Install-Patch.ps1']:shutil.copy2(OUT/name,public/name)
 shutil.copy2(OUT/'Install-Patch.cmd',public/'Install-Patch.cmd')
 for name in OWN_CS_SOURCES:shutil.copy2(source/name,public/name)
 for name in ['Launcher.cs','WideLauncher.cs','WideLauncherQHD.cs'] :shutil.copy2(WORK/name,public/name)
 shutil.copy2(OUT/'Restore-Patch.ps1',public/'Restore-Patch.ps1')
 shutil.copytree(OUT/'docs',public/'docs',dirs_exist_ok=True)
 shutil.copytree(OUT/'third-party',public/'third-party',dirs_exist_ok=True)
 events=public/'world-events';events.mkdir(exist_ok=True)
 for name in WORLD_EVENT_SOURCES:shutil.copy2(WORK/name,events/name)
 text(events/'README.md',WORLD_SOURCE_README)
 # Build tooling is useful, but requires the developer's private, owned game inputs.
 shutil.copy2(Path(__file__),public/'build_patch_release.py')
 shutil.copy2(WORK/'launcher/build.ps1',public/'build-launcher.ps1')
 shutil.copy2(WORK/'launcher/coffee_qr.py',public/'coffee_qr.py')
 shutil.copy2(WORK/'SteelRecovery.cs',public/'SteelRecovery.cs')
 launcher_art=('dominion_atlas.png','legend_machine_atlas.png')
 for name in launcher_art:shutil.copy2(WORK/name,public/name)
 allowed_public={'coffee_qr.py','SteelRecovery.cs','build-launcher.ps1',*launcher_art,'README.md','PatchEngine.cs','Install-Patch.ps1','Install-Patch.cmd','Restore-Patch.ps1','build_patch_release.py',*OWN_CS_SOURCES,'Launcher.cs','WideLauncher.cs','WideLauncherQHD.cs','third-party/cnc-ddraw-LICENSE.txt'}
 allowed_public.update('docs/'+name for name in [*guides,'CHANGELOG.md','확장캠페인-v090-사용법.txt','보스-아군배치-수정-v091.txt','유적수호대-v0150-사용법.txt','퀘스트개편-v0160-사용법.txt',WORLD_GUIDE,FIELD_GUIDE,VISUAL_GUIDE,RAID_GUIDE,OFFICER_GUIDE])
 allowed_public.update('world-events/'+name for name in [*WORLD_EVENT_SOURCES,'README.md'])
 assert {p.relative_to(public).as_posix() for p in public.rglob('*') if p.is_file()}==allowed_public,'Unexpected public source file; inspect the version output before packaging'
 assets=ROOT/('assets-'+VERSION_TAG);assets.mkdir(exist_ok=True)
 paths=[(f'SteelEmpire-Rework-v{VERSION}-PatchOnly.zip',OUT),(f'SteelEmpire-Rework-v{VERSION}-PatchSource.zip',public)]
 for name,folder in paths:
  with zipfile.ZipFile(assets/name,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
   for p in sorted(folder.rglob('*')):
    if p.is_file():z.write(p,p.relative_to(folder).as_posix())
  with zipfile.ZipFile(assets/name) as z:assert z.testzip() is None
 text(assets/'SHA256SUMS.txt',''.join(sha(p.read_bytes())+'  '+p.name+'\n' for p in sorted(assets.iterdir()) if p.name!='SHA256SUMS.txt'))
 text(ROOT/'build-report.json',json.dumps({p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in assets.iterdir()},indent=2))
 print((ROOT/'build-report.json').read_text(encoding='utf-8-sig'))

README='# 강철제국 리워크 v0.30.1\n\n[배포 목록](https://github.com/pol2002co-cloud/steel-empire-rework/releases) · [버그 제보](https://github.com/pol2002co-cloud/steel-empire-rework/issues)\n\n## 떠돌이 용병단과 포룸 감옥\n\n- 월드맵의 금빛 후광과 반짝이는 별빛은 떠돌이 용병단 8개 부대의 표식입니다. 전차·항공기·레이드 보스, 상단과 수송대, 공연단의 크기와 색을 원본 지도에 맞췄습니다.\n- 전투군단을 떠돌이 부대 두 칸 이내로 접근시킨 뒤 해당 부대를 눌러 **야전 교전**을 선택하세요. 같은 도시 부근에 주둔한 전투군단도 출격할 수 있습니다.\n- 떠돌이 용병단 8개 중 하나를 격파하면 그 지휘관이 포룸 감옥으로 이송됩니다. 패배·퇴각 시 수감되지 않습니다. 시간이 지나도 석방 전에는 다시 출전하지 않습니다.\n- **F6 → 인사 / 포로 → 떠돌이 포로 / 협상**에서 한 명씩 석방하거나 **포룸 감옥 / 일괄 석방**을 이용하세요. 석방일부터 90일 안에 포룸 또는 기존 지정 도시의 주점에서 계약하면 포룸 막사에 합류합니다.\n- 좌석에 보이지 않으면 **주점 주인 → 석방 지휘관 영입 → 다음 명단**을 확인하세요. 기한이 지나면 다시 야전으로 돌아갑니다. 구버전의 기존 영입 기한은 유지됩니다.\n\n## 포룸 관청과 전역 지도\n\n- 포룸 관청을 누르면 원래 관청 업무와 함께 **지휘 본부(F6)**, **도시 업무(F7)**, **의뢰와 작전 수첩(F8)**이 나타납니다. 시청·정부청사로 발전해도 같은 메뉴가 나옵니다. 특수병기 제작과 재배치는 정비창(F9)에서 진행합니다.\n- 도시 업무에서 연구·파견·무역을 선택하세요. 전승 훈련과 레이드, 지휘관 영입은 **전승 / 레이드 / 영입**에 있습니다. 작전 수첩에서 도시와 주둔군, 공연 및 행사표를 확인합니다.\n- **지휘 본부 → 인사 / 포로 → 포로 / 영웅·일반 → 전원 석방**을 누르면 대상 수를 보여줍니다. 영웅과 일반 포로가 함께 있다면 일반 포로만 석방할 수도 있습니다. 석방 확정을 눌러야 명단에서 빠집니다.\n- 떠돌이 지휘관 외의 일반 포획 대상이 있는 전투에서 승리하면 전투당 한 번, 5% 확률로 최대 한 명을 잡습니다. 고유 영웅을 우선합니다. 퇴각하거나 모의전에서 싸우면 잡히지 않습니다.\n- 새 전역 의뢰는 수락 후 방문·납품·건설·점령해야 합니다. 목적지의 기존 주둔군은 밖으로 출발했다가 돌아오거나 다른 군단을 보내세요. 자원은 도착 시 공통 재고에서 빠집니다. 물품은 군단 가방에, 기체는 해당 군단에 배치해 가져가세요. 이미 완공한 건물은 포룸에 귀환해 인계합니다. 현장 사건은 도착 후 선택지를 고릅니다. 업데이트 전 수락한 의뢰는 이전 조건을 따릅니다.\n- 월드맵에서 떠돌이 용병단과 레이드 부대를 눌러 출격할 수 있습니다. 미니맵 빨강은 떠돌이, 주황은 레이드·보복입니다. 아래 그림은 원본 보병·전차와 리워크 부대 14종을 같은 배율로 확대한 식별표입니다.\n\n![월드맵 부대 식별표](docs/field-units-preview.png)\n\nWindows용 강철제국 한국어 원본 보유자를 위한 비공식 누적 패치입니다. 처음 설치할 때도 이전 패치가 필요 없습니다. 게임 본편은 포함되지 않습니다.\n\n![리워크 런처 작전 본부](docs/launcher.png)\n\n## 설치와 업데이트\n\n1. 게임과 에디터를 종료합니다. 자동 업데이트를 지원하는 기존 런처는 **업데이트 확인**을 누르세요. 수동 설치할 때는 런처도 종료하세요.\n2. 수동 설치는 **PatchOnly.zip**을 게임 폴더 밖에 모두 풀고 `Install-Patch.cmd`를 실행합니다. `SteelEmpire.exe`가 있는 원본 게임 폴더를 선택하세요.\n3. 설치가 끝나면 게임 폴더의 **SteelReworkLauncher.exe**를 실행하세요. 기존 저장을 이어 할 수 있습니다. 주요 사건 전이나 영구 해고 전에는 다른 슬롯에도 저장하세요.\n\n설치기는 원본 실행 파일과 Data.pak, patch102.pak, Bg.pak, Map.pak, MiniGame.pak를 확인합니다. 이전 리워크 사용자는 ReworkBackups 안에 검증 가능한 원본 실행 파일이 있어야 합니다. 변경 데이터인 patch.delta를 설치 파일과 함께 두세요. 별도 수정판 또는 원본이 없는 환경은 설치를 중단합니다.\n\n교체 전 파일과 저장은 게임 폴더의 ReworkBackups에 백업합니다. 해당 버전 백업 안의 Restore-Patch.ps1을 게임과 런처가 종료된 상태에서 실행하면 교체 전 파일을 복원합니다. 저장은 자동으로 되돌리지 않습니다. 최신판에서 저장한 기록은 이전 버전에서 정상적으로 열리지 않을 수 있습니다.\n\n## v0.29.4 런처 긴급 수정\n\nv0.29.3 설치 후에도 런처가 v0.29.2로 표시되어 업데이트를 반복하는 문제를 수정했습니다. 게임과 에디터를 종료하고 런처에서 **업데이트 확인**을 누르세요. 자동 설치가 어려우면 런처도 닫고 위 누적 패치를 수동으로 설치하세요. v0.29.3의 게임 수정 사항이 포함됩니다.\n\n## v0.29.3 변경 사항\n\n- 밀로셰비치·그락쿠스·베브 결투에서 아군 임시 부대를 파견대와 분리했습니다. 첫 파견대가 전투에 대신 나오거나 사건 종료 시 해산되는 문제를 막습니다.\n- 중장갑 해병 교리의 방어력 +15를 아군 해병 인물 정보창에도 표시합니다. 전투 보정은 한 번만 적용되며 저장된 기본 방어력은 바뀌지 않습니다.\n- 기존 저장을 이어서 사용할 수 있습니다. 이미 잘못된 부대로 전투가 시작됐거나 파견대가 사라졌다면 업데이트 후 사건 시작 전 저장을 불러오세요.\n\n## v0.29.2 변경 사항\n\n적이 점령한 도시에서 공격 안내 직후 전투에 진입할 때 게임이 종료되던 오류를 수정했습니다. 기존 저장을 그대로 사용할 수 있습니다.\n\n## v0.29.1 변경 사항\n\n- 포룸에서 주점 주인과 대화할 때 확인창이 겹쳐 열리는 것을 막고, 대기 인물 또는 의뢰인 정보가 없을 때의 예외 처리를 보강했습니다.\n- 런처 버튼과 탭을 오갈 때 이전 글자나 그림이 남는 현상을 개선했습니다.\n- 개발자 커피에 선택 후원용 토스 QR을 넣었습니다. 모든 기능은 후원 없이 이용할 수 있습니다.\n\n[그림으로 보는 플레이 가이드 HTML 다운로드](https://github.com/pol2002co-cloud/steel-empire-rework/releases/download/v0.29.1/SteelEmpire-Rework-v0.29.1-Guide.html)\n\n## 누적판의 주요 기능\n\n- **작전 본부 런처**에서 게임 실행, 화면 설정, 에디터, 패치 노트, 버그 제보와 개발자 커피 안내를 이용할 수 있습니다. 후원은 선택 사항이며 현재 결제 링크는 없습니다.\n- **포로와 영웅**은 지휘 본부의 인사 메뉴에서 관리합니다. 적 고유 영웅을 최대 7명까지 수용하고 레벨당 5,000겔더로 영입합니다. 본거지에서 수장이 빠지면 부관이 대행합니다. **영구 해고 시 해당 인물이 필요한 사건을 진행할 수 없게 될 수 있습니다.**\n- **점령과 행군**은 국가별 수도와 영주 교체, 주둔과 탈환, 정규군의 독립 행군을 지원합니다.\n- **사무라이와 전투**에는 독립 병과, 레이드, 떠돌이 용병단과 수비대 등 그동안의 개발판 변경이 포함됩니다.\n- **화면 개편**으로 시작 메뉴, 불러오기, 인물 정보, 시설과 전투 화면의 공통 UI가 바뀝니다.\n\n[포로와 영웅 사용법](docs/포로와-영웅-가이드-v0290.md) · [국가 점령 안내](docs/국가점령-가이드-v0280.md) · [전승 및 레이드](docs/전승과-레이드-플레이가이드.md)\n\n## 배포 구성\n\nPatchOnly가 설치용이며 PatchSource는 공개 가능한 설치·편집 도구와 리워크 소스입니다. 원본 게임 데이터와 개인 저장은 포함하지 않습니다. 소스만으로 게임 전체를 빌드할 수 없습니다. 압축 파일의 SHA-256은 릴리스의 SHA256SUMS.txt에서 확인할 수 있습니다.\n'

WORLD_SOURCE_README='''# 신규 전역 이벤트 자체 작성 소스

field_operations_atlas.png와 boss_profiles_atlas.png는 새 현장·기체 그림의 원본입니다. quest_art.py가 게임에서 읽는 QuestScenes.sqa를 생성합니다.
world_event_simple_catalog.py는 38종의 단일 목표·자동 완료 사건 데이터입니다.
world_event_catalog.py는 기존 진행 카드·보상의 호환성 유지를 위한 이전 사건 데이터입니다.
world_event_state.py는 저장 상태, world_event_actions.py는 원본 함수 연결,
world_event_native.c는 사건 UI·목표 진행, world_events_patch.py는 CP949 표와 고정 주소 코드 생성을 담당합니다.
world_tour_actions.py는 일반 댄서·영웅 댄서의 자체 자동 공연 정산 연결을 담당합니다.
expedition_native.c와 expedition_catalog.py는 별도 파견대·유적·제작의 UI와 규칙을 담당합니다.
expedition_actions.py는 원본 인원 편성·경험치·귀환 처리와 연결하고,
expedition_storage.py/expedition_storage.h는 원본 저장 함수와 손상 검사·안전한 추가 기록을 연결합니다.
ruin_visits.py는 네 실제 유적의 원본 스크립트 진입을 관찰하며 기존 이야기 처리를 유지합니다.
world_event_compile.py는 개발 워크스페이스의 검증된 프로젝트 로컬 Zig를 사용합니다.

원본 실행 파일·게임 데이터·기준 인물 표·저장·메모리 덤프·개인 검증 자료·컴파일러는 포함하지 않습니다.
이 폴더만으로 게임을 실행하거나 전체 리워크를 재빌드할 수 없습니다.
실행 파일 연결과 통합 검사는 개발자의 원본 보유 워크스페이스와 이전 누적 패치 모듈이 필요합니다.
검사 파일은 구현 검토용으로 포함하며 실제 게임 장기 플레이 검증을 대신하지 않습니다.
test_world_event_simple_catalog.py와 test_world_event_simple.py는 새 목표와 상태 이행을 검사합니다.
test_goal_occupation.py는 원본 도시 진입·철수 함수와 군사 점령 판정을 검사합니다.
test_ruin_guardians.py는 연간 3단계 진행·승패·저장·보상 중복 방지를 검사합니다.
test_ruin_guardian_actions.py는 12개 편성의 원본 전투 생성·배치·장비·정리 경로를 검사합니다.
test_expedition_auto.py는 실제 성공률·추가 지급률 기준의 자동 편성을 전수 조합과 비교합니다.
test_quest_usability.py, test_expedition_usability.py, test_ruin_random.py는 목표 안내·반복 파견·연간 추첨을 검사합니다.
'''
if __name__=='__main__':build()
