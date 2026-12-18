"""Current hosted v0.101 delivery plus historical README, static-page/privacy/license contracts.
GitHub Pages is retired. docs/ is historical material, NOT the current download host.
The v0.096 README is an exact pinned provenance snapshot;06.1 stays immutable history.
"""
from pathlib import Path
from html.parser import HTMLParser
import hashlib
import json
import re
ROOT=Path(__file__).resolve().parents[1]
SITE='https://null-choir.jaymoney.chatgpt.site'
HISTORICAL_README_COMMIT='a9679651df223dbe34465f27319bc59e2704326c'
HISTORICAL_README_SHA256='07e8bbf8ab3021a23b215fca5cfe09f473fa0074b3bfc200af4d80d89f0f3da7'
PREVIEW061_DOWNLOAD='https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-06-1-Apple-Silicon.zip'
PREVIEW061_SHA256='b65e081ea4d81c8a49728d8f465990c0aa2318b3d7a778084f4f6d699fc8a95a'
PREVIEW061_ZIP_BYTES='289931781'
PREVIEW061_ZIP_BYTES_DISPLAY='289,931,781'
PREVIEW061_PCK_SHA256='fc43c05bff0dabd9966f4ca3959fd9bd3cf5a87f92a544863058de36204e3b7c'
PREVIEW061_EXPORT_SOURCE='4a5268e5b80bf937f5e2b0a0f8ce4ac6363ced4a'
PREVIEW061_SOURCE='5e3032b0204809e994281ce7ede09f44424b6ee2'
PREVIEW061_SOURCE_TREE='088208959db676bfcb021df572a83ccc435e88d5'
ROLLBACK_DOWNLOAD='https://github.com/ihearttokyo/null-choir/releases/download/v0.2.3-alpha.4/NULL-CHOIR-0.2.3-alpha.4-major-features-preview-06-Apple-Silicon.zip'
ROLLBACK_SHA='79f8e2e3e90a5a987344bbbb97be4bd032e060db385ac2717ee172ee4df6ee16'
ROLLBACK_PCK='8d4b4c2dbf5d3289f081a666619fbb6a9d8c8cb4ec3cabddfdfe60484dfc6d60'
DOWNLOAD='https://github.com/ihearttokyo/null-choir/releases/download/v0.096/Null-Choir-v0.096.zip'
SHA256='c2870e2d5720b5670d75d03726772883f246b29d15687c326fb6bca24c0648e5'
ZIP_BYTES='295933561'
ZIP_BYTES_DISPLAY='295,933,561'
PCK_SHA256='0d78aeb75abed85a58d8d4adb3172723bcce63b1249b2a4fa070240332096265'
EXPORT_SOURCE='94be1cd0ec80339c16b583e352b4b30222623b7f'
EXPORT_GAME_TREE='b84318807da8dbf760f31a3d77d0780b3611c550'
EXPORTABLE_FILES=504
EXPORTABLE_PROJECTION_SHA256='96bb842cdcbc7e7b0bbccbf693f710234b3627f7d1139724dcca8821f32b4de4'
# Exact pre-v0.097 README retained as historical evidence; these assertions do
# not describe the current primary release or download destination.
historical_readme_path=ROOT/'docs/releases/provenance/README-v0.096.md'
historical_readme=historical_readme_path.read_text()
readme=historical_readme
assert hashlib.sha256(historical_readme_path.read_bytes()).hexdigest()==HISTORICAL_README_SHA256, 'Historical v0.096 README snapshot must remain byte-exact'
assert HISTORICAL_README_COMMIT=='a9679651df223dbe34465f27319bc59e2704326c'
release=(ROOT/'docs/releases/v0.096.md').read_text()
preview061_release=(ROOT/'docs/releases/major-features-preview-06-1.md').read_text()
current_readme=(ROOT/'README.md').read_text()
current_release=(ROOT/'docs/releases/v0.097.md').read_text()
artifact_raw=(ROOT/'docs/releases/v0.097-artifact.json').read_bytes()
assert hashlib.sha256(artifact_raw).hexdigest()=='073b0caa0e53ab0fc0c7a68c07a1124a9c7b22e573b4e3fc5465c2094d63a246', 'Exact actually verified97 artifact manifest required; no metadata-only rebaseline'
artifact=json.loads(artifact_raw)
assert artifact['schema']=='null-choir-verified-release-artifact-v1'
assert artifact['version']=='0.097'
download97=artifact['download_url']
archive=artifact['archive'];pck=artifact['pck']
source_projection=artifact['source_projection'];exported_projection=artifact['exported_projection']
editor_delta=artifact['editor_project_delta'];verification=artifact['verification'];evidence=artifact['evidence']
assert archive['filename']=='Null-Choir-v0.097.zip'
assert download97=='https://github.com/ihearttokyo/null-choir/releases/download/v0.097/Null-Choir-v0.097.zip'
assert isinstance(archive['bytes'],int) and archive['bytes']>0
assert re.fullmatch(r'[0-9a-f]{64}',archive['sha256'])
assert isinstance(pck['bytes'],int) and pck['bytes']>0 and re.fullmatch(r'[0-9a-f]{64}',pck['sha256'])
assert artifact['source_commit']=='e8f2de5c4728938632552813de84703885145486'
for projection in (source_projection,exported_projection):
    assert projection['files']==506 and re.fullmatch(r'[0-9a-f]{64}',projection['sha256'])
assert len(editor_delta['removed_settings'])==2
assert editor_delta['removed_settings']==[
    'renderer/rendering_method.mobile="mobile"',
    'textures/default_filters/use_nearest_mipmap_filter=false',
]
assert re.fullmatch(r'[0-9a-f]{64}',editor_delta['before_sha256'])
assert re.fullmatch(r'[0-9a-f]{64}',editor_delta['after_sha256'])
assert all(verification[k] is True for k in ['developer_id','notarized','stapled','gatekeeper','packed_resource'])
assert evidence=={'source_native_frames':326,'source_native_chapters':8,'actual_pck_render_frames':16,
                  'actual_pck_renderer':'mobile/metal','physical_input':False,'sustained_fps':False,
                  'listening':False,'full_campaign':False}
current_primary=current_readme.split('## Playtest download',1)[1].split('### ',1)[0]
assert re.search(r'\[Enter the NULL CHOIR download page\]\('+re.escape(SITE)+r'/?\)',current_primary)
assert 'ihearttokyo.github.io' not in current_primary
release101=(ROOT/'docs/releases/v0.101.md').read_text()
for value in ('https://github.com/ihearttokyo/null-choir/releases/download/v0.101/Null-Choir-v0.101.zip',
              '778fab11d60fd8cf5d00766f80538cdee0956c2616a9443596010f99ea96269d',
              '517d3c42e06a63f077f2498bbb95d3f046a0bb99c53bbdf6a9af6ee1c39f7247',
              '281,428,219 bytes','166ccec1a1bf89821b176ce7125e21676b5356d4/game'):
    assert value in current_primary and value in release101, value
assert 'v0.101 release details' in current_primary and 'Current release: Null Choir v0.101' in current_readme
current_primary=current_readme.split('### v0.100 rollback and verification',1)[1].split('### ',1)[0]
release100=(ROOT/'docs/releases/v0.100.md').read_text()
for value in ('https://github.com/ihearttokyo/null-choir/releases/download/v0.100/Null-Choir-v0.100.zip',
              '1ff5c19812e0a8aeeac3b6f10b4129003cd012afe4cbe6193326656707094d48',
              '93962a81dea03c31effe5c3d3cd17c3919d8c83f63dd07d1a7fe237fa5f89784',
              '281,427,586 bytes','47f066fdb44e0e4d743226129a5b603ffc6e5990/game'):
    assert value in current_primary and value in release100, value
assert 'v0.100 release details' in current_primary
assert 'Q/R cycles acquired weapons' in current_readme and 'Q/Tab cycles' not in current_readme
current_primary=current_readme.split('### v0.099 rollback and verification',1)[1].split('### ',1)[0]
assert 'https://github.com/ihearttokyo/null-choir/releases/download/v0.099/Null-Choir-v0.099.zip' in current_primary
assert '0d04b4c2a6f5cca3617bd1d80fcc1843c9cb28c78bfa058f64ea1a375d885b09' in current_primary and '297,709,696 bytes' in current_primary
assert '15411dfdf9c7bea1b0489e7adace01200db66b1a17691a062227249c2445febd' in current_primary and '77a80921c510e627f4abdf3825ae978234651c3b/game' in current_primary
assert 'v0.099 release details' in current_primary
release99=(ROOT/'docs/releases/v0.099.md').read_text()
assert all(v in release99 for v in ('https://github.com/ihearttokyo/null-choir/releases/download/v0.099/Null-Choir-v0.099.zip','0d04b4c2a6f5cca3617bd1d80fcc1843c9cb28c78bfa058f64ea1a375d885b09','15411dfdf9c7bea1b0489e7adace01200db66b1a17691a062227249c2445febd','77a80921c510e627f4abdf3825ae978234651c3b'))
current_primary=current_readme.split('### v0.097 rollback and verification',1)[1].split('### ',1)[0]
assert re.search(r'\[Download[^\]]*v0\.097[^\]]*\]\('+re.escape(download97)+r'\)',current_primary)
assert archive['sha256'] in current_primary and format(archive['bytes'],',')+' bytes' in current_primary
assert pck['sha256'] in current_primary
assert 'macOS 14' in current_primary and 'Apple Silicon' in current_primary
assert artifact['source_commit']+'/game' in current_primary
assert 'https://github.com/ihearttokyo/null-choir/tree/'+artifact['source_commit'] in current_primary
assert 'work-in-progress update' in current_primary and 'not a completed campaign' in current_primary
assert all(word in current_primary for word in ['Developer ID-signed','Apple-notarized','stapled','Gatekeeper','packed-resource'])
assert 'Keep system security protections enabled.' in current_primary
assert 'no slow-walk modifier' in current_readme.lower() and 'shift' in current_readme.lower()
assert 'physical input, human listening and sustained fps remain unverified' in current_readme.lower()
assert 'genuine native8k/editable chapter masters remain unfinished' in current_readme.lower()
assert download97 in current_release and archive['sha256'] in current_release
assert str(archive['bytes']) in current_release and pck['sha256'] in current_release
assert artifact['source_commit'] in current_release and str(source_projection['files'])+' files' in current_release
assert source_projection['sha256'] in current_release and exported_projection['sha256'] in current_release
assert 'editorconfig' in current_release.lower()
assert all(setting in current_release for setting in editor_delta['removed_settings'])
assert editor_delta['before_sha256'] in current_release and editor_delta['after_sha256'] in current_release
assert all(word in current_release.lower() for word in ['physical input, human listening and sustained fps remain unverified',
    'genuine native8k/editable chapter masters remain unfinished','not a completed campaign'])
assert '__V0096_' not in readme+release+SHA256+ZIP_BYTES+ZIP_BYTES_DISPLAY+PCK_SHA256+EXPORT_SOURCE+EXPORT_GAME_TREE+EXPORTABLE_PROJECTION_SHA256, 'v0.096 actual artifact/source/security metadata is pending; never publish an unfilled draft'
for digest in [EXPORT_SOURCE,EXPORT_GAME_TREE]:
    assert re.fullmatch(r'[0-9a-f]{40}',digest), 'Exact export snapshot/game-tree identities required'
assert '__PREVIEW061_' not in readme+release+SHA256+ZIP_BYTES+ZIP_BYTES_DISPLAY+PCK_SHA256, 'Preview06.1 metadata is pending; do not publish an unfilled release-copy draft'
assert re.fullmatch(r'[0-9a-f]{64}',SHA256) and re.fullmatch(r'[0-9a-f]{64}',PCK_SHA256)
assert EXPORT_SOURCE=='94be1cd0ec80339c16b583e352b4b30222623b7f', 'Bind the exact shipping source including its verifier-only derivation, not a later documentation commit'
assert EXPORT_GAME_TREE=='b84318807da8dbf760f31a3d77d0780b3611c550', 'Game-tree identity belongs only to the exported94be snapshot, not an arbitrary merged successor'
assert EXPORTABLE_FILES==504 and re.fullmatch(r'[0-9a-f]{64}',EXPORTABLE_PROJECTION_SHA256), 'Exact preserved production/exportable projection required, not full-tree equivalence'
assert re.fullmatch(r'[0-9]+',ZIP_BYTES) and int(ZIP_BYTES)>0
assert ZIP_BYTES_DISPLAY==format(int(ZIP_BYTES),','), 'Archive display size must equal the exact verified byte count'
primary=readme.split('## Playtest download',1)[1].split('### ',1)[0]
assert re.search(r'\[Enter the NULL CHOIR download page\]\('+re.escape(SITE)+r'/?\)',primary), 'Current entry must be the existing ChatGPT Site'
assert 'ihearttokyo.github.io' not in primary, 'Retired Pages must not be the primary host'
assert re.search(r'\[Download[^\]]*v0\.096[^\]]*\]\('+re.escape(DOWNLOAD)+r'\)',primary), 'Current primary must match the exact verified v0.096 package'
assert SHA256 in primary and ZIP_BYTES_DISPLAY+' bytes' in primary, 'Primary archive identity must match the verified v0.096 package'
assert EXPORT_SOURCE+'/game' in primary, 'Pin the exact export source'
assert 'Shipping source snapshot (exported)' in primary, 'Do not invent a premerge source SHA or shared full-tree claim'
assert 'macOS 14' in primary and 'Apple Silicon' in primary
assert 'Developer ID-signed' in primary and 'Apple-notarized' in primary
assert 'Keep system security protections enabled.' in primary
assert 'work-in-progress update' in primary and 'not a completed campaign' in primary
assert 'releases/download/v0.096/Null-Choir-v0.096.zip' in primary
assert 'stapled' in primary and 'Gatekeeper' in primary and 'packed-resource' in primary, 'Retain actual exact-package verification claims, not source-only readiness'
assert ROLLBACK_DOWNLOAD in readme and ROLLBACK_SHA in readme and '289,894,541 bytes' in readme
assert '2ae7ab195417635a8cb7f181c977e9611e791af67f918d3bdc9d4422d81742ff' in readme
for rollback in ['major-features-preview-05-Apple-Silicon.zip','major-features-preview-04-Apple-Silicon.zip','major-features-preview-03-Apple-Silicon.zip','major-features-preview-02-Apple-Silicon.zip','chapter-preview-Apple-Silicon.zip','releases/tag/v0.2.3-alpha.2']:
    assert rollback in readme, 'Earlier verified rollback link retained: '+rollback
assert '__PREVIEW05_VERIFIED_' not in readme and '__PREVIEW06_' not in readme, 'Do not publish unfilled older release-copy templates'
assert '<!-- Local release-copy draft:' not in readme, 'Remove local-only marker after the public archive is verified'
preview05=readme.split('### What changed in Major Features Preview 05\n',1)[1].split('### What changed in Major Features Preview 04\n',1)[0]
for name in ['Impact Tool','Rivet Pistol','Scattergun','Sawtooth Repeater','Marrow Launcher','Choir Disruptor']:
    assert name in preview05, 'List every shipped weapon: '+name
assert 'gameplay statistics, firing cadence and existing HUD placement are unchanged' in preview05
assert 'not first-person screenshots' in preview05
assert 'Gate assemblies first ship in Preview 06, not in Preview 05.' in preview05
assert 'Neither Preview 05 nor Preview 06 is a completed Alpha 4 milestone.' in preview05
assert '960×200' in preview05 and 'idle pose' in preview05
preview06=readme.split('### What changed in Major Features Preview 06\n',1)[1].split('### What changed in Major Features Preview 05\n',1)[0]
for chapter in ['Intake','Foundry','Processional','Reliquary','Nursery','Ossuary','Inversion','Heart']:
    assert chapter in preview06, 'Identify each delivered threshold: '+chapter
for invariant in ['Blood and Ivory','collider','key requirements','route authority','save format','weapon balance','not native8K chapter masters','not a whole-map rebuild']:
    assert invariant in preview06, 'Keep accurate delivered scope: '+invariant
preview061=readme.split('### What changed in Major Features Preview 06.1\n',1)[1].split('### What changed in Major Features Preview 06\n',1)[0]
for feature in ['forward-aiming Rivet Pistol','idle','fire','recover','editable master','portable exporter','16-color','beetle','spring blob','antenna bird','owned playback time','measured Music-bus frequency bands','No Tyrian code or assets','weapon statistics and firing timing are unchanged','other five weapon designs','all eight living thresholds','pause','reduced motion','ownership']:
    assert feature.lower() in preview061.lower(), 'Keep accurate06.1 feature copy: '+feature
assert DOWNLOAD in release and SHA256 in release and ZIP_BYTES in release and PCK_SHA256 in release
assert EXPORT_SOURCE in release and EXPORT_GAME_TREE in release and EXPORTABLE_PROJECTION_SHA256 in release
assert str(EXPORTABLE_FILES)+' files' in release and 'CI-fixture/documentation successor' in release
assert 'not an assertion about a later merged full game tree' in release and 'external release ledger after merge' in release
assert 'verifier-only derivation' in release and 'not fresh gameplay footage' in release
assert '94be1cd0ec80339c16b583e352b4b30222623b7f/tools/art_consumer_compatibility.py' in release
assert PREVIEW061_DOWNLOAD in preview061_release and PREVIEW061_SHA256 in preview061_release and PREVIEW061_ZIP_BYTES in preview061_release and PREVIEW061_PCK_SHA256 in preview061_release
assert PREVIEW061_EXPORT_SOURCE in preview061_release and PREVIEW061_SOURCE in preview061_release and PREVIEW061_SOURCE_TREE in preview061_release
assert PREVIEW061_DOWNLOAD in readme and PREVIEW061_SHA256 in readme and PREVIEW061_ZIP_BYTES_DISPLAY+' bytes' in readme
assert PREVIEW061_DOWNLOAD in release and PREVIEW061_SHA256 in release and PREVIEW061_PCK_SHA256 in release and PREVIEW061_ZIP_BYTES_DISPLAY+' bytes' in release
assert ROLLBACK_DOWNLOAD in preview061_release and ROLLBACK_SHA in preview061_release and ROLLBACK_PCK in preview061_release
for limit in ['human physical-input','audible-listening','music-fit','sustained-FPS','whole-campaign','not Alpha 4 or full-goal completion']:
    assert limit in preview061_release, 'Retain immutable06.1 qualification limit: '+limit
for feature in ['22 arranged','244','12 shot-effect','44 world recovery','32','Space','Worker','Nursery Warden','not a general headshot','Doom-inspired']:
    assert feature in release, 'Keep accurate delivered96 scope: '+feature
assert 'Walk over' in release and '**E**' in release and 'finite' in release

for limit in ['human physical-input','audible-listening','music-fit','sustained-FPS','whole-campaign','not Alpha 4 or full-goal completion']:
    assert limit in release, 'Retain actual qualification limit: '+limit
previous=(ROOT/'docs/releases/major-features-preview-06.md').read_text()
assert ROLLBACK_DOWNLOAD in previous and ROLLBACK_SHA in previous and '289,894,541' in previous
assert 'a126e4064e33190c7da8b42503c4b1a6c05b43b1' in previous and '6e798220c16594c56f8be84cd959764999037157' in previous
assert 'No new human physical-play' in previous and 'full-campaign claim' in previous
# Historical static page checks remain real; they no longer dictate README's current version.
class Page(HTMLParser):
    def __init__(self):super().__init__();self.tags=[]
    def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
page=ROOT/'docs/index.html';assert page.is_file(), 'Retain historical public-page source'
text=page.read_text();dom=Page();dom.feed(text);links=[a for t,a in dom.tags if t=='a']
assert ('html',{'lang':'en'}) in dom.tags
assert any(t=='meta'and a.get('name')=='viewport'for t,a in dom.tags)
assert any(a.get('class')=='skip'and a.get('href')=='#main'for a in links)
assert len([t for t,a in dom.tags if t=='h1'])==1
assert not any(t in ['script','iframe','video','audio']for t,a in dom.tags)
assert 'Illustrated key art'in text and 'not a gameplay screenshot'in text
assert '© 2026 ihearttokyo'in text
for private in ['/Users/','whatsapp.net','Jared','Bland']:assert private not in text and private not in readme and private not in current_readme
css=(ROOT/'docs/site-assets/splash.css').read_text()
for rule in [':focus-visible','max-width:760px','@media(max-width:480px)','repeat(2,minmax(0,1fr))','.skip:hover{color:var(--ink)}','@media(max-width:1100px)']:
    assert rule in css, 'Retain actual historical responsive/focus rule: '+rule
asset=ROOT/'docs/site-assets/arch.jpg';assert asset.is_file()and asset.stat().st_size<1_500_000
assert (ROOT/'LICENSE').read_bytes()==(ROOT/'game/licenses/NULL-CHOIR.txt').read_bytes()
license_text=(ROOT/'LICENSE').read_text()
assert 'Copyright (c) 2026 ihearttokyo. All rights reserved.'in license_text
assert 'Third-party components remain governed by their own notices and licenses.'in license_text
assert 'Jared'not in license_text and 'Bland'not in license_text
workflow=(ROOT/'.github/workflows/site.yml').read_text()
assert 'pull_request:'in workflow and 'python3 -B tests/test_splash.py'in workflow
assert 'contents: read'in workflow and 'persist-credentials: false'in workflow
for path in ['LICENSE','game/licenses/NULL-CHOIR.txt','README.md','AGENTS.md','CHECKPOINT.md','tests/test_splash.py']:
    assert "      - '"+path+"'"in workflow, 'Relevant ownership/delivery changes must run this check'
for retired in ['deploy-pages','upload-pages-artifact','pages: write','id-token: write']:
    assert retired not in workflow, 'Retired GitHubPages deployment must not be reintroduced'
agents=(ROOT/'AGENTS.md').read_text()
assert 'matching tested standalone build'in agents and 'unverified build'in agents
print('PASS current101 release and historical100/99/97/96/Preview06.1/Preview06 historical rollback contract, historical page accessibility/privacy, license parity and non-deploying CI')
