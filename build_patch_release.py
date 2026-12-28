"""Private build: no original game bytes or decoded assets enter the output tree."""
from pathlib import Path
import os, hashlib, json, shutil, struct, subprocess, sys, zipfile
ROOT=Path(__file__).resolve().parent
WORK=ROOT.parents[1]/'steel-rework'
GAME=Path('C:/Games/DGGL/EoSteel_Win')
VERSION='0.44.0'
GAMEPLAY_VERSION=VERSION
PREVIOUS_TAG='v0430'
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

WORLD_EVENT_SOURCES+=('field_sprites.py','test_prison_roaming.py','test_inn_release.py','test_siege_lookup.py','test_field_units.py','test_forum_desk.py','test_profiles.py','test_roads25.py','test_operations.py','test_edition.py','test_frontier.py','test_simulation.py','test_issue2.py','dialog_withdrawal.py','test_city_attack.py','tavern_safety.py','test_tavern_bartender.py')
WORLD_EVENT_SOURCES+=('test_field_roundtrip.py','raid_hd_sources.py','test_raid_hd.py',
 'forum_atlas.png','test_forum_art.py','unit_remaster.py','test_unit_remaster.py',
 'building_remaster.py','test_building_remaster.py','city_remaster.py','test_city_remaster.py',
 'gallery_remaster.py','test_gallery_remaster.py','event_remaster.py','test_event_remaster.py',
 'effects_remaster.py','test_effects_remaster.py','test_field_motion.py','SteelFullHD.glsl')
WORLD_EVENT_SOURCES=tuple(dict.fromkeys(WORLD_EVENT_SOURCES+('caravan.c', 'command_ui.c', 'exchange_ui.c', 'guild_panel.c', 'imperial_atlas.c', 'port_ui.c', 'regional_market.c', 'remnants.c', 'roster_ui.c', 'shipping.c', 'shipping_art.c', 'trade_icons.c', 'trade_routes.c', 'boss_facing_patch.py', 'command_icons.py', 'imperial_map.py', 'trade_icons.py', 'terrain.py', 'sea_routes.py', 'test_arrival39.py', 'test_port_ui.py', 'test_ship_save.py', 'test_ship_events.py', 'test_sea_routes.py', 'test_return_trip.py', 'test_guild_ui.py', 'test_market_guild.py', 'test_trade_routes39.py', 'test_forum_defeat.py', 'test_payoff.py', 'test_governor_speech.py', 'test_enemy_front.py', 'test_specialties.py', 'test_caravan.py', 'test_exchange_ui.py', 'test_favorites.py', 'test_defense_log.py', 'test_monthly_market.py', 'test_campaign37.py', 'test_imperial_atlas.py', 'test_roster_ui.py', 'test_legacy_tactics.py', 'test_remnants.py', 'test_market_save.py', 'test_autosnap.py', 'test_economy_qol.py', 'test_command_ui.py', 'test_battle_auto.py', 'test_forum_supply.py', 'test_hq_entry.py', 'test_hq_full.py', 'test_migrate25.py', 'test_regional_market.py', 'test_siege_front.py', 'test_trade_roads.py', 'test_city_attack_matrix.py', 'test_caranto_return.py', 'test_dominion.py', 'test_delivery_singleton.py', 'test_specialty_ui.py', 'test_market38.py', 'test_remnant_save.py')))
WORLD_EVENT_SOURCES+=('ship_field.c','test_ship_field.py','test_ship_cargo.py','test_field_ship.py')
WORLD_EVENT_SOURCES=tuple(n for n in WORLD_EVENT_SOURCES if n!='command_icons.py') # removed in v0.43
WORLD_EVENT_SOURCES+=('war_room.c','test_war_room.py','test_audit043.py','test_won_commas.py')
WORLD_EVENT_SOURCES+=('strait_art.h','test_board_keys.py','test_text_limits.py','medal_patch.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def text(p,t):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t,encoding='utf-8-sig')
def unpack(pak):
 return {n:decode(pak[o:o+s]) if f else pak[o:o+s] for n,f,o,s,r in entries(pak)}
def build():
 OUT.mkdir(exist_ok=True);(OUT/'payload').mkdir(exist_ok=True)
 meta=json.loads((WORK/'manifest.json').read_text(encoding='utf-8'))
 assert meta['version']==VERSION==GAMEPLAY_VERSION
 original=next(p.read_bytes() for p in (GAME/'ReworkBackups').rglob('SteelEmpire.exe') if sha(p.read_bytes())==meta['source_sha256'])
 engine=(WORK/'package/SteelEmpire.exe').read_bytes();assert sha(engine)==meta['output_sha256']
 pak=(WORK/'package/patch104.pak').read_bytes();updated=unpack(pak)
 archives={};patches=[];chunks=bytearray()
 # Keep the manifest small enough for old launchers. patch.delta contains
 # bytewise differences only. Each input, output and the stream are checked.
 index={}
 for arc in ('Data.pak','patch102.pak','Bg.pak','MiniGame.pak','Map.pak',
             'Human.pak','Machine.pak','Body.pak','Turret.pak','World.pak','Battle.pak','Event.pak','Building.pak'):
  raw=(GAME/arc).read_bytes()
  for n,fl,pos,length,size in entries(raw):
   if n not in updated or n in index:continue
   if n.endswith('.cmp') and arc!='patch102.pak':continue
   if arc not in archives:archives[arc]=sha(raw)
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
 # Store the engine using the same verified binary XOR stream as graphics.
 # An inline JSON patch no longer fits the 2 MiB manifest limit of installed launchers.
 assert len(engine)>=len(original)
 engine_change=dict(source_sha256=sha(original),target_sha256=sha(engine),length=len(engine),
                    offset=len(chunks),insert_at=0,insert_length=0)
 chunks.extend(x^y for x,y in zip(original.ljust(len(engine),b'\0'),engine))
 (OUT/'patch.delta').write_bytes(chunks)
 previous=json.loads((ROOT/('output-'+PREVIOUS_TAG)/'patch-manifest.json').read_text(encoding='utf-8-sig'))
 # Local pre-release with prestige and the first two reprisal variants.
 support=sorted({'e8ef2d57c9ddde819ed4fb448c9515abc4bb103af365ea205a8a46d59fa51d7b','f97435a628389ff3658c957edf337df3751fdf53edde8de766101462af40936a','d64899e1cd654632c767c88a88e12f1b09658e3f6dc6e6f26ffc2eb94fecbfe0','ae85806beb2967d5b08283cdf6173d5afa1f8967d5d9640b639c848c76907fa3',previous['engine']['target_sha256'],*previous['supported_executable_hashes'],meta['source_sha256'],meta['output_sha256'],*[sha(p.read_bytes()) for p in WORK.glob('SteelEmpire-v*.exe')]})
 # Include the tested development builds whose owners receive this release.
 for label in ('035','036','037','038','0381','039','040','041','0411','042','043'):
  rec=WORK.parent/'checks'/(label+'-verified.json')
  if rec.is_file():
   snapshot=json.loads(rec.read_text('utf-8-sig'))
   for key in ('prior','installed'):
    record=snapshot.get(key,{}).get('SteelEmpire.exe','')
    current=(record['sha256'] if isinstance(record,dict) else record).lower()
    if len(current)==64 and all(x in '0123456789abcdef' for x in current):support.append(current)
 support=sorted(set(support))
 assert 'CurrentVersion="'+VERSION+'"' in (WORK/'launcher/UpdateLauncher.cs').read_text(encoding='utf-8-sig')
 # Keep release resources and binaries separate from the local development launcher.
 stage=ROOT/('launcher-'+VERSION_TAG)
 stage.mkdir(exist_ok=True)
 (stage/'hd').mkdir(exist_ok=True)
 shutil.copy2(WORK/'hd/HDUpgrade.cs',stage/'hd/HDUpgrade.cs')
 launch=stage/'launcher';launch.mkdir(exist_ok=True)
 for name in ('build.ps1','coffee_qr.py','UpdateLauncher.cs','Hangar.cs','HangarLogic.cs','LauncherIcon.cs','HangarTests.cs','UpdaterTests.cs'):
  shutil.copy2(WORK/'launcher'/name,launch/name)
 for name in ('dominion_atlas.png','legend_machine_atlas.png'):shutil.copy2(WORK/name,stage/name)
 subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(launch/'build.ps1'),'-Release','-Test']+
                (['-CoffeeQr',os.environ['STEEL_RELEASE_QR']] if os.environ.get('STEEL_RELEASE_QR') else ['-ShippedQr',str(WORK.parent/'checks/coffee.qr')]),check=True) # fails without the QR
 payload=['SteelRework.exe','SteelRework169.exe','SteelReworkQHD.exe','ddraw.dll','ddraw.ini','SteelFullHD.glsl','SteelCharacterEditor-사용법.txt','SteelRework169-사용법.txt']
 for name in payload:shutil.copy2(WORK/'package'/name,OUT/'payload'/name)
 renderer=WORK.parent/'checks/SteelHD.dll'
 assert sha(renderer.read_bytes())=='5d3152a4bb3726700f6ddcd6d4460c2a5ce402f6a2838a4098ad47c1568e6a6e'
 shutil.copy2(renderer,OUT/'payload/ddraw.dll')
 shutil.copy2(launch/'SteelReworkLauncher.exe',OUT/'payload/SteelReworkLauncher.exe')
 payload.append('SteelReworkLauncher.exe')
 for folder,names in [(WORK/'launcher',['SteelReworkLauncher-사용법.txt']),
                      (WORK/'editor',['SteelEquipmentEditor-사용법.txt'])]:
  for name in names:
   shutil.copy2(folder/name,OUT/'payload'/name);payload.append(name)
 helpfile=OUT/'payload/SteelReworkLauncher-사용법.txt'
 text(helpfile,helpfile.read_text('utf-8-sig').replace('[v0.44.0-dev 로컬 개발본]','[v0.44.0 잔광 해협과 키보드 교역]'))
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
 manifest=dict(changes_sha256=sha(chunks),version=VERSION,gameplay_version=GAMEPLAY_VERSION,engine=engine_change,archives=archives,entries=patches,pak_sha256=sha(pak),supported_executable_hashes=support,payload={n:sha((OUT/'payload'/n).read_bytes()) for n in payload})
 assert len(json.dumps(manifest,ensure_ascii=False,separators=(',',':')))<2097152, 'Previous launchers must be able to parse the manifest'
 text(OUT/'patch-manifest.json',json.dumps(manifest,ensure_ascii=False,separators=(',',':')))
 for name in ['Install-Patch.ps1','PatchEngine.cs']:text(OUT/name,(ROOT/name).read_text(encoding='utf-8-sig'))
 (OUT/'Install-Patch.cmd').write_text('@echo off\r\npowershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0Install-Patch.ps1"\r\npause\r\n',encoding='ascii')
 restore=(ROOT.parent/'Restore-Update.ps1').read_text(encoding='utf-8-sig').replace("'patch104.pak',","'patch104.pak','ReworkCharacterTemplates.dat','QuestScenes.sqa','"+WORLD_GUIDE+"',")
 restore=restore.replace("'patch104.pak',","'SteelRecovery.exe','SteelFullHD.glsl','SteelArt.hdp','patch104.pak',")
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
 shutil.copy2(launch/'preview-100-0.png',docs/'launcher.png')
 text(docs/'harbor.md',HARBOR_GUIDE);guides.append('harbor.md')
 for shot in ('town','yard','map','buy','pirate'):
  name='harbor-'+shot+'.png';guides.append(name)
  path='044/'+shot+'.png'
  shutil.copy2(WORK.parent/'checks'/path,docs/name)
 for name,shot in [('harbor-sailing.png','044/sea.png'),('capital.png','0411-atlas/capital.png'),('command-board.png','044/board-world.png')]:
  shutil.copy2(WORK.parent/'checks'/shot,docs/name);guides.append(name)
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
 patcher=events/'world_events_patch.py'
 patcher.write_text(patcher.read_text('utf-8').replace('ROOT/"hd/ship_rows.h"','ROOT.parent/"hd/ship_rows.h"'),encoding='utf-8')
 text(events/'README.md',WORLD_SOURCE_README)
 # Build tooling is useful, but requires the developer's private, owned game inputs.
 shutil.copy2(Path(__file__),public/'build_patch_release.py')
 text(public/'build-launcher.ps1',(WORK/'launcher/build.ps1').read_text('utf-8-sig').replace(r'$PSScriptRoot\..\hd\HDUpgrade.cs',r'$PSScriptRoot\hd\HDUpgrade.cs'))
 hd=('HDUpgrade.cs','build_renderer.ps1','steel_hd.h','ship_hd.h','ship_rows.h','compile_ships.cjs','ironfleet.png','test_hd_match.py')
 (public/'hd').mkdir(exist_ok=True)
 for name in hd:shutil.copy2(WORK/'hd'/name,public/'hd'/name)
 shutil.copy2(WORK/'launcher/coffee_qr.py',public/'coffee_qr.py')
 shutil.copy2(WORK/'SteelRecovery.cs',public/'SteelRecovery.cs')
 launcher_art=('dominion_atlas.png','legend_machine_atlas.png')
 for name in launcher_art:shutil.copy2(WORK/name,public/name)
 allowed_public={'coffee_qr.py','SteelRecovery.cs','build-launcher.ps1',*launcher_art,'README.md','PatchEngine.cs','Install-Patch.ps1','Install-Patch.cmd','Restore-Patch.ps1','build_patch_release.py',*OWN_CS_SOURCES,'Launcher.cs','WideLauncher.cs','WideLauncherQHD.cs','third-party/cnc-ddraw-LICENSE.txt'}
 allowed_public.update('docs/'+name for name in [*guides,'CHANGELOG.md','확장캠페인-v090-사용법.txt','보스-아군배치-수정-v091.txt','유적수호대-v0150-사용법.txt','퀘스트개편-v0160-사용법.txt',WORLD_GUIDE,FIELD_GUIDE,VISUAL_GUIDE,RAID_GUIDE,OFFICER_GUIDE])
 allowed_public.update('world-events/'+name for name in [*WORLD_EVENT_SOURCES,'README.md'])
 allowed_public.update('hd/'+name for name in hd)
 assert {p.relative_to(public).as_posix() for p in public.rglob('*') if p.is_file()}==allowed_public,'Unexpected public source file; inspect the version output before packaging'
 assets=ROOT/('assets-'+VERSION_TAG);assets.mkdir(exist_ok=True)
 paths=[(f'SteelEmpire-Rework-v{VERSION}-PatchOnly.zip',OUT),(f'SteelEmpire-Rework-v{VERSION}-PatchSource.zip',public)]
 for name,folder in paths:
  with zipfile.ZipFile(assets/name,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
   for p in sorted(folder.rglob('*')):
    if p.is_file():z.write(p,p.relative_to(folder).as_posix())
  with zipfile.ZipFile(assets/name) as z:assert z.testzip() is None
 # HD edition: the same patch plus the already published HD art, applied in one run without further downloads.
 hd_name=f'SteelEmpire-Rework-v{VERSION}-HD.zip'
 with zipfile.ZipFile(assets/hd_name,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z, zipfile.ZipFile(ROOT/'SteelEmpire-Rework-v0.32.1-HD-Addon.zip') as addon:
  for p in sorted(OUT.rglob('*')):
   if p.is_file() and p.name!='Install-Patch.cmd':z.write(p,p.relative_to(OUT).as_posix())
  z.writestr('Install-HD.cmd','@echo off\r\npowershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0Install-HD.ps1"\r\npause\r\n')
  z.write(ROOT/'Install-HD.ps1','Install-HD.ps1')
  for p in (ROOT/'HD321.cs',ROOT/'HDInstall.cs',WORK/'hd/HDUpgrade.cs'):z.write(p,'hd/'+p.name)
  z.write(WORK.parent/'checks/SteelArt035.delta','hd/SteelArt035.delta',zipfile.ZIP_STORED)
  with addon.open('art.bin') as src,z.open('hd/art.bin','w') as dst:shutil.copyfileobj(src,dst,1<<20)
 # Keep optional HD data out of the old launcher's 64 MiB / 128 MiB limits.
 patch=assets/paths[0][0]
 with zipfile.ZipFile(patch) as package:
  assert patch.stat().st_size<=64*1024**2
  assert sum(f.file_size for f in package.infolist())<=128*1024**2
 delta=WORK.parent/'checks/SteelArt035.delta'
 assert sha(delta.read_bytes())=='e0cb94f749e2a07421d516c0b6a24d7eafc5cab6040184e0c699dcd5a77e346b'
 shutil.copy2(delta,assets/delta.name)
 assert {f.name for f in assets.iterdir()}-{'SHA256SUMS.txt'}=={paths[0][0],paths[1][0],hd_name,delta.name}
 text(assets/'SHA256SUMS.txt',''.join(sha(p.read_bytes())+'  '+p.name+'\n' for p in sorted(assets.iterdir()) if p.name!='SHA256SUMS.txt'))
 text(ROOT/('build-report-'+VERSION_TAG+'.json'),json.dumps({p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in assets.iterdir()},indent=2))
 print((ROOT/('build-report-'+VERSION_TAG+'.json')).read_text(encoding='utf-8-sig'))

README='# 강철제국 리워크 v0.44.0 · 잔광 해협\n\n[최신 릴리스](https://github.com/pol2002co-cloud/steel-empire-rework/releases/latest) · [버그 제보](https://github.com/pol2002co-cloud/steel-empire-rework/issues) · [항해 가이드](docs/harbor.md)\n\n이 문서는 v0.44.0 소스 기준입니다. 배포 시점에 따라 [최신 릴리스](https://github.com/pol2002co-cloud/steel-empire-rework/releases/latest)의 버전이 다를 수 있습니다. 해상 교역은 v0.40.0 이상에 포함됩니다.\n\n### 어떤 파일을 받을까요?\n\n| | HD 버전 | 일반 버전 |\n|---|---|---|\n| 원본 게임이 없다면 (전체판) | `FullGame-HD.zip` | `FullGame.zip` |\n| 원본 게임이 있다면 (패치) | `HD.zip` | `PatchOnly.zip` |\n\n게임 내용은 모두 같습니다. HD 버전은 풀HD 원화까지 들어 있습니다.\n\n- **전체판:** 압축을 모두 풀고 `SteelReworkLauncher.exe`를 실행하세요. Program Files에는 풀지 마세요.\n- **패치:** 압축을 모두 풀고 게임과 런처를 종료한 뒤 `Install-HD.cmd`(HD) 또는 `Install-Patch.cmd`(일반)를 실행하세요.\n- 이미 하고 있다면 런처에서 **업데이트 확인**을 누르세요.\n\n### v0.44.0에서 바뀐 것\n\n- 새 해상 작전 **잔광 해협**: 배로 항구를 돌며 세 등대를 다시 켭니다. 선택에 따라 결말이 세 가지로 갈리고 보상이 모든 배에 적용됩니다. F8 상황판에서 L을 누르세요.\n- 교역소와 항만·조선소를 키보드로 쓸 수 있습니다. 버튼 왼쪽 글자가 단축키입니다.\n- 추천 항로가 손해 보는 항구를 고르지 않고, 하루에 가장 많이 버는 항로를 알려 줍니다. 추천 수량은 운항비를 남기고 살 수 있는 만큼입니다.\n- 해상 교역 이익이 지나치게 커서 조정했습니다. 수요 지역의 매각가, 운항비, 건조비, 해적 현상금이 바뀌었습니다. 매각가는 육상 교역에도 적용됩니다.\n- 버튼 문구, 금액 단위, 항구 이름표 위치를 정리했습니다.\n- 경보가 울린 도시가 다른 경로로 먼저 점령되면 함락 표시가 남던 문제를 고쳤습니다.\n\n![새 지휘 상황판](docs/command-board.png)\n\n### 수도에 방문하거나 공성을 시작하려면\n\n제국 선포 전후 모두 일반 이동으로 수도에 들어갈 수 있습니다. 적군이 주둔한 곳과 본편 사건은 기존 조건이 적용됩니다. 용병단 본거지의 해방 조건과 3단계 공성도 유지됩니다.\n\n수도를 점령하려면 제국 선포 후 전투군단을 주둔시키세요. **F8 → 다음 목표 → 제국 통치 → 수도 공략**에서 수도를 고르고 **다음 공성 시작**을 누르세요. 기존 공성 진척은 유지됩니다.\n\n![제국 지도에서 수도 공략](docs/capital.png)\n\n### HD 선박과 월드맵 항해\n\n- 쾌속선은 60개, 화물선은 108개, 무장선은 72개까지 싣습니다. 확장 선창을 달면 24개가 늘어납니다.\n- **항만·조선소 → 항로 미리보기**에서 비용 없이 항로를 확인하세요. 출항 후 교역소를 닫으면 배가 월드맵에서 움직입니다.\n- 월드맵에서 **F8 → 3 → 1 → 5 내 선박 찾기**로 원하는 배의 위치로 이동하세요. 선박 HD 그림은 패치에 포함됩니다.\n\n![조선소의 선박 세 종류](docs/harbor-yard.png)\n\n### 항구에서 첫 교역 시작하기\n\n- 수송대가 마을에 도착하면 **F7 → 교역소 → 도착 화물**을 누르세요. 상품과 수량을 확인하고 매각할 수 있습니다.\n- **교역소 → 항만·조선소**에서 쾌속선·화물선·무장선을 건조합니다. 최대 3척이 15개 항구를 오갑니다. 항구 개방 상태는 캠페인 진행에 따라 달라집니다.\n- 빈 배로 **추천 항로 찾기 → 추천 상품 보기 → 선박에 매입 → 확정**을 누릅니다. **항로 지도로 → 출항 준비 → 확정**을 누르고 교역소를 닫으면 항해가 시작됩니다.\n- 해적을 만나면 함포 사격, 회피 사격, 협상, 도주를 선택합니다. 폭풍을 만나면 피항하거나 강행합니다. 입항한 배의 화물은 직접 판매하세요.\n\n[화면으로 보는 항해 가이드](docs/harbor.md)\n\n### v0.32.1 이후 누적 변경\n\n도시별 특산품과 시세, 왕복 교역로, 상회 투자, 육상 습격 대응, 제국 통치 지도, 수비 기록과 지휘관 선택 화면을 포함합니다. 완납 후 독촉, 아군 점령 대사, 적의 도시 공세와 포룸 함락 시 종료 오류도 수정했습니다.\n\n### 선택 설치와 저장 호환\n\n- **HD 원화**는 설치한 런처의 HD 원화 버튼에서 적용합니다. 필요한 자료를 자동으로 받아 검증합니다. `SteelArt035.delta`는 런처가 사용하는 추가 자료이며 직접 실행할 필요가 없습니다.\n- v0.40.0의 선박과 화물은 유지되며 선박이 없던 이전 저장은 빈 선단으로 시작합니다. 새 버전에서 저장한 기록은 구버전으로 열지 마세요. 이전 버전으로 돌아갈 계획이라면 업그레이드 전 저장을 따로 보관하세요.\n- 원본 게임은 전체판(FullGame)에만 들어 있고, 개인 저장은 어디에도 넣지 않습니다. PatchSource는 공개용 소스이고 SHA256SUMS.txt는 파일 검증용입니다.\n\n## 관련 안내\n\n[포로와 영웅](docs/포로와-영웅-가이드-v0290.md) · [국가 점령](docs/국가점령-가이드-v0280.md) · [전승 및 레이드](docs/전승과-레이드-플레이가이드.md)\n\n공개 소스에는 원본 게임 자료, 전체 빌드 환경과 개인 저장이 포함되지 않습니다. 게임을 실행하려면 보유한 원본에 누적 패치를 적용하세요.\n'
HARBOR_GUIDE='# 상선으로 첫 수익 내기\n\n모든 마을에서 **F7 → 교역소**로 들어갑니다. 포룸에서는 3번입니다. 항구가 없는 내륙에서 새 배를 주문하면 포룸 외항에서 건조합니다. 아래 화면의 가격, 위험과 목적지는 플레이 상황에 따라 바뀝니다.\n\n## 도착한 수송대의 짐 팔기\n\n오른쪽 아래 **도착 화물**을 누르면 해당 군단이 가져온 상품이 선택됩니다. 수량을 확인하고 **화물 매각 → 확정**을 누르세요. 도착한 수송대가 여럿이면 군단 교체로 골라 보세요. 현지에서 방금 산 상품은 도착 화물에 포함되지 않습니다.\n\n![포룸 교역소의 도착 화물](harbor-town.png)\n\n## 배 고르기\n\n**항만·조선소**에서 빈 자리를 고릅니다. 건조 주문을 확정하고 교역소를 닫으면 시간이 흐릅니다. 상선은 육상 군단과 별개로 최대 세 척까지 보유합니다.\n\n| 선종 | 적재 | 하루 이동 칸 | 함포 | 비용 | 기간 |\n|---|---:|---:|---:|---|---|\n| 제비급 쾌속선 | 60 | 96 | 22 | 300,000겔더와 철 20 | 1일 |\n| 들소급 화물선 | 108 | 60 | 28 | 600,000겔더와 철 45 | 2일 |\n| 해오라기급 무장선 | 72 | 76 | 42 | 500,000겔더와 철 80 | 3일 |\n\n![선종별 비교와 건조 주문](harbor-yard.png)\n\n확장 선창은 적재 한도를 24개 늘려 줍니다. 화물선에는 최대 132개까지 실을 수 있습니다. 매매 화면에서 10개씩 수량을 바꿀 수 있습니다.\n\n## 선적하고 출항하기\n\n정박한 배를 선택하고 **추천 항로 찾기**를 누르세요. 빈 배는 추천 상품을 가득 실었을 때의 예상 차익에서 운항비를 빼고, 짐이 있으면 현재 실은 상품 전체를 기준으로 비교합니다. 하루에 가장 많이 버는 항구를 고르며, 이익이 나는 곳이 없으면 그렇게 알려 줍니다. 직접 고를 때는 지도 위 항구를 누르세요.\n\n![출항 전 예상 시간과 운항비](harbor-map.png)\n\n**추천 상품 보기 → 선박에 매입 → 확정**을 누르세요. 다른 상품은 **화물 매매 → 항구 상품**에서 고릅니다. 추천 상품은 운항비를 남기고 살 수 있는 만큼 수량이 채워지니, 필요하면 줄이세요. 예시에서는 회중시계 60개에 2,490,000겔더를 지불합니다. 언더힐까지 운항비 15,200겔더를 내면 예상 순익은 212,800겔더입니다. 입항할 때 시세가 달라지거나 통행료를 내면 실제 수익이 달라집니다.\n\n![회중시계 60개 매입](harbor-buy.png)\n\n**항로 지도로 → 출항 준비 → 확정**을 누르고 교역소를 닫으세요. 어느 마을에서나 항만을 열어 각 배의 위치와 남은 시간을 볼 수 있습니다. 입항한 배를 선택하고 **화물 매매 → 선박 화물 매각**을 누르세요. 도착한 마을에서는 **도착 화물**도 사용할 수 있습니다.\n\n## 바다 위에서 내 배 찾기\n\n정박한 배의 목적지를 고르고 **항로 미리보기**를 누르세요. 실제 운항비는 출항을 확정할 때만 지불합니다.\n\n- **월드맵 → F8 → 3 → 1 → 5 내 선박 찾기**에서 호선을 고르면 그 배가 있는 곳으로 이동합니다.\n- 항만을 열면 각 배의 항로와 진행률, 도착까지 남은 시간을 볼 수 있습니다. 교역소를 닫으면 게임 시간이 흐릅니다.\n- 해적과 폭풍을 만나면 배가 멈춥니다. 미니맵에 빨간색으로 표시된 배를 확인하세요.\n\n![항해 중인 제비급 쾌속선](harbor-sailing.png)\n\n## 해적과 폭풍에 대응하기\n\n조우 보고를 받으면 교역소의 **항만·조선소**에서 해당 호선을 선택합니다. 명령이 필요한 배만 대기합니다.\n\n![해적 조우 시 함포 사격과 협상](harbor-pirate.png)\n\n- 적선 내구를 모두 깎으면 현상금을 받습니다. 현상금은 실은 화물 1개당 100겔더씩 늘어납니다. 함포 사격은 화력이 높고 회피 사격은 피해를 덜 받습니다.\n- 협상하면 통행료를 냅니다. 도주 실패나 대파 시 화물의 4분의 1을 잃고 입항이 늦어집니다.\n- 폭풍에서 피항하면 24시간이 더 걸립니다. 강행하면 선체 내구가 18 줄어듭니다.\n- 정박 후 **수리·개조**에서 내구를 회복하거나 선창, 기관, 장갑포 중 하나를 선택합니다. 내구가 25 미만이면 수리 후 출항하세요.\n'
WORLD_SOURCE_README='''# 신규 전역 이벤트 자체 작성 소스

월드맵의 선박과 미니맵은 ship_field.c에서 그립니다. hd 폴더의 선박 헤더는 미리 생성했습니다. 원화에서 헤더를 다시 만들려면 본인이 보유한 extracted/Data.pak/steel.pal과 Node.js의 sharp, pngjs를 준비하고 저장소 루트에서 node hd/compile_ships.cjs를 실행하세요.

해상 교역은 shipping.c와 port_ui.c, 항구 간 항로는 sea_routes.py, 선박 그림은 shipping_art.c에서 관리합니다. exchange_ui.c에서 도착 화물을 선택합니다. 육로와 해상은 regional_market.c의 정산 로직을 공유합니다.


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
