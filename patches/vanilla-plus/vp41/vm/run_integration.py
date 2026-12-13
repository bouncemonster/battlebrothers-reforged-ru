"""Bounded VP4.1 integration. Vendor bytes immutable; synthetic engine only."""
from __future__ import annotations
import argparse,base64,hashlib,json,os,platform,re,shutil,subprocess,zlib
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parent
ACTIVE_RUN=None
BASE_LOCK_SHA='482ea058d9ec9827815ea866c47ce059732671844e23c06a41c545cccf5597b8'
EXPORT_SHA='c3418f64b03cc79e9bc1807f4e7352765203195f0c2bdef35c995cbbad830ad0'
CORPUS_SHA='37e8212e2e24d12279a239201d5cc2addcabd8fb997734c7577883a7ef62dd08'
NEW={'mod_druid_0.5.2.zip':'c8b43aa2716f7d7f9fd475ac3275588c42b8a2c0813fa44a3fc89dfd1a138e29','mod_necro_0.5.2.zip':'3761f05593604756b9290d59895d2c4ef256c1c51e5ec32dcabc5c0ea8811987'}
OWN=['harness.nut','engine_vp41.nut','checks_vp4.nut','checks_curse.nut','checks_xbe.nut','checks_vp41.nut']
def sha(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def nut(path,obj):path.write_text('return '+json.dumps(obj,ensure_ascii=False)+';\n',encoding='utf-8')
def member_name(raw):
 p=PurePosixPath(raw)
 if p.is_absolute() or '..' in p.parts or '\\' in raw:raise ValueError('Unsafe archive member '+raw)
 return p.as_posix()
def readzip(path,pin):
 data=path.read_bytes()
 if sha(data)!=pin:raise ValueError('Archive pin mismatch '+str(path))
 result={}
 with ZipFile(path) as z:
  for info in z.infolist():
   name=member_name(info.filename)
   if info.is_dir() or not name.endswith('.nut'):continue
   if name in result:raise ValueError('Duplicate archive member '+name)
   result[name]=z.read(info)
 return result

def main():
 global ACTIVE_RUN
 p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
 g.add_argument('--base-export',type=Path);g.add_argument('--base-inputs',type=Path)
 p.add_argument('--new-inputs',type=Path,required=True);p.add_argument('--corpus',type=Path,required=True)
 p.add_argument('--sq',type=Path,required=True);p.add_argument('--run-name',required=True)
 p.add_argument('--overlay-zip',type=Path);p.add_argument('--overlay-sha256')
 p.add_argument('--no-msu',action='store_true',help='Also execute one useful missing dependency scenario for the expanded graph')
 a=p.parse_args()
 if not re.fullmatch('[a-z][a-z0-9_-]*',a.run_name):p.error('Invalid run-name')
 run=ROOT/'runs'/a.run_name;run.mkdir(parents=True,exist_ok=False);ACTIVE_RUN=run
 if sha((ROOT/'base-lock.json').read_bytes())!=BASE_LOCK_SHA:raise ValueError('Pinned base manifest changed')
 lock=json.loads((ROOT/'base-lock.json').read_text(encoding='utf-8'));members={};origins={};inputs=[]
 if a.base_export:
  raw=a.base_export.read_bytes()
  if sha(raw)!=EXPORT_SHA:raise ValueError('Export pin mismatch')
  x=json.loads(zlib.decompress(raw))
  if x['archives']!=lock['archives']:raise ValueError('Archive metadata differs from pinned manifest')
  for name,m in x['members'].items():
   name=member_name(name);body=base64.b64decode(m['body_base64'],validate=True)
   if sha(body)!=m['sha256'] or lock['members'].get(name)!={'archive':m['archive'],'sha256':m['sha256']}:raise ValueError('Export member mismatch '+name)
   members[name]=body;origins[name]=m['archive']
  inputs=[dict(x,verification='provenance metadata; raw ZIP not available in cloud') for x in lock['archives']]
  verification={'mode':'verified-script-export','export_sha256':sha(raw),'raw_base_archives_verified_here':False}
 else:
  for item in lock['archives']:
   for name,body in readzip(a.base_inputs/item['file'],item['sha256']).items():
    if name in members:raise ValueError('Duplicate base script '+name)
    members[name]=body;origins[name]=item['file']
   inputs.append(dict(item,verification='exact raw ZIP SHA256 verified'))
  verification={'mode':'verified-15-raw-archives','raw_base_archives_verified_here':True}
 observed={n:{'archive':origins[n],'sha256':sha(b)} for n,b in sorted(members.items())}
 if observed!=lock['members']:raise ValueError('Base source closure differs from exact 510-member lock')
 base=dict(members);base_origins=dict(origins)
 for name,pin in NEW.items():
  path=a.new_inputs/name
  for n,b in readzip(path,pin).items():
   if n in members:raise ValueError('Base/new script collision '+n)
   members[n]=b;origins[n]=name
  inputs.append({'file':name,'sha256':pin,'verification':'exact raw ZIP SHA256 verified','bytes':path.stat().st_size})
 author_members=dict(members);author_origins=dict(origins)
 if bool(a.overlay_zip)!=bool(a.overlay_sha256):raise ValueError('Overlay path and SHA256 required together')
 if a.overlay_zip:
  if not re.fullmatch('[a-f0-9]{64}',a.overlay_sha256):raise ValueError('Invalid overlay hash')
  for n,b in readzip(a.overlay_zip,a.overlay_sha256).items():
   if n in members:raise ValueError('Overlay collision '+n)
   members[n]=b;origins[n]=a.overlay_zip.name
  inputs.append({'file':a.overlay_zip.name,'sha256':a.overlay_sha256,'verification':'exact raw ZIP SHA256 verified','bytes':a.overlay_zip.stat().st_size})
 corpus_raw=a.corpus.read_bytes()
 if sha(corpus_raw)!=CORPUS_SHA:raise ValueError('Corpus pin mismatch')
 corpus=json.loads(corpus_raw)
 if len(corpus)!=65 or len({x['id'] for x in corpus})!=65:raise ValueError('Corpus count/IDs mismatch')
 closure={n:{'archive':origins[n],'sha256':sha(b)} for n,b in sorted(members.items())}
 binary=a.sq.resolve(strict=True); env=dict(os.environ,TZ='UTC',LC_ALL='C.UTF-8',PYTHONDONTWRITEBYTECODE='1')
 version=subprocess.run([str(binary),'-v'],capture_output=True,timeout=10,env=env)
 version_text=(version.stdout+version.stderr).decode('utf-8','replace').strip()
 if version.returncode!=0 or not version_text.startswith('Squirrel 3.0.7 stable '):raise ValueError('Runtime must identify as Squirrel 3.0.7 stable')
 receipt={'schema':1,'scope':'standalone Squirrel bounded joint VP4.1 integration; synthetic engine boundaries',
  'native_verified':False,'save_compatibility_verified':False,'campaign_verified':False,'ui_verified':False,'installed':False,'vendor_modified':False,'host_platform':platform.system(),
  'base_verification':verification,'source_package_provenance':lock['source_package'],'inputs':inputs,
  'base_source_closure_sha256':sha(canonical(observed)),'source_closure_sha256':sha(canonical(closure)),
  'source_closure_count':len(closure),'base_lock_sha256':BASE_LOCK_SHA,'collected_members':closure,'corpus_sha256':CORPUS_SHA,
  'sq_sha256':sha(binary.read_bytes()),'sq_version':(version.stdout+version.stderr).decode('utf-8','replace').strip(),
  'expected_scenarios':['baseline14','joint17']+(['joint18'] if a.overlay_zip else [])+(['missing-msu'] if a.no_msu else []),
  'run_complete':False,'runner_sha256':sha(Path(__file__).read_bytes()),'harness_sha256':{n:sha((ROOT/n).read_bytes()) for n in OWN},'scenarios':{},
  'synthetic_boundaries':['Game engine Const fixture enums, prototypes, actor/world/tactical services, graphics sinks and IO discovery','Engine WeakTableRef modeled using native Squirrel weakref; MSU.asWeakTableRef remains exact vendor code','Unrelated MSU addons remain registerMod sinks as in VP4 harness; full msu/load not executed'],
  'known_limitations':['Exact base Rosetta 0.5.0 translatePerk mutates shared perk definitions; switching RU to Off does not restore already translated perk objects. This existing behavior is explicitly characterized, not repaired.'],
  'not_covered':['Native game startup','Campaign and save compatibility','Rendered UI and art assets','Full MSU services','Reforged/DynamicPerks branches','Complete battle simulation','Steam Deck runtime reproduction','Full engine WeakTableRef semantics beyond modeled weak lifetime and forwarding'] + (['Raw VP4 ZIP validation in cloud export mode'] if a.base_export else [])}
 def run_case(label,source,source_origins,baseline,mode='paired'):
  work=run/label;work.mkdir()
  for n in OWN:shutil.copyfile(ROOT/n,work/n)
  for n,b in source.items():
   target=work/'vfs'/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
  nut(work/'index.nut',sorted(n[:-4] for n in source))
  regular={'mod_hooks.zip','mod_modern_hooks-0.7.0.zip','mod_msu-1.9.0.zip','mod_stdlib_2.6.zip','mod_rosetta_0.5.0.zip','mod_camps_and_artifacts_3.6.1.zip','mod_backgrounds_and_events_0.9.zip','mod_background_perks_2.6.2.zip','mod_hackflows_perks_1.6.3.zip','mod_bbru_camps_ice_ru_1.0.0.zip','mod_standout_enemies_1.4.1.zip','mod_retinue_ups_1.3.0.zip','mod_AC_2.1.zip'}
  nut(work/'overlay_preloads.nut',sorted(n[:-4] for n in source if n.startswith('scripts/!mods_preload/') and source_origins[n] not in regular))
  troops=set()
  for n,b in source.items():
   if n.startswith('camps_and_artifacts/config/spawnlist'):troops.update(re.findall(r'World\.Spawn\.Troops\.(\w+)',b.decode('utf-8-sig')))
  nut(work/'troops.nut',sorted(troops));nut(work/'xbe_cases.nut',corpus);nut(work/'xbe_baseline.nut',baseline)
  command=[str(binary),'-d','harness.nut',mode]
  try:
   proc=subprocess.run(command,cwd=work,capture_output=True,timeout=55,env=env);out,err,code,timed=proc.stdout,proc.stderr,proc.returncode,False
  except subprocess.TimeoutExpired as e:out,err,code,timed=e.stdout or b'',e.stderr or b'',None,True
  (work/'stdout.log').write_bytes(out);(work/'stderr.log').write_bytes(err)
  text=out.decode('utf-8','replace');lines=text.splitlines();used=sorted(set(x[5:] for x in lines if x.startswith('READ ')))
  checks=[x[5:] for x in lines if x.startswith('PASS ')];errors=[x[6:] for x in lines if x.startswith('ERROR ')]
  ok=code==0 and not err and not timed and 'SUITE FAIL' not in text and lines.count('SUITE PASS '+mode)==1
  if mode=='paired':
   ok=ok and not errors
   if 'scripts/!mods_preload/mod_bbru_xbe_ru.nut' in source:ok=ok and sum(x.startswith('XBE CORPUS CASE\t') for x in lines)==65
   if 'scripts/!mods_preload/mod_druid.nut' in source:ok=ok and 'PASS VP4.1 no new loader or hook errors across the targeted joint behavior paths' in lines
   if label=='joint18':ok=ok and 'PASS VP4.1 exact author lookup values allow final RU correction after guard probes' in lines
  result={'checks_pass':ok,'exit_code':code,'stderr_empty':not err,'timeout':timed,'command':command,'checks':checks,'check_count':len(checks),'errors':errors,
   'warnings':[x[5:] for x in lines if x.startswith('WARN ')],'executed_members':{n:{'archive':source_origins[n],'sha256':sha(source[n])} for n in used},'executed_member_count':len(used),
   'foreign_pattern_samples':{f[1]:f[2] for f in (x.split('\t',2) for x in lines if x.startswith('PATTERN SAMPLE\t'))},
   'xbe_corpus_case_count':sum(x.startswith('XBE CORPUS CASE\t') for x in lines),'vp41_observations':[x for x in lines if x.startswith('VP41 ')],
   'stdout_sha256':sha(out),'stderr_sha256':sha(err)}
  receipt['scenarios'][label]=result
  receipt['run_complete']=set(receipt['scenarios'])==set(receipt['expected_scenarios'])
  receipt['harness_checks_pass']=receipt['run_complete'] and all(x['checks_pass'] for x in receipt['scenarios'].values())
  (run/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
  print(label,'PASS' if ok else 'FAIL',len(checks),'checks',len(used),'vendor members',flush=True)
  if not ok:print(text[-3000:]);print(err.decode('utf-8','replace')[-3500:])
  return result
 # Exact old fourteen inputs are reconstructed solely to retain the old four-sample comparison.
 before={n:b for n,b in base.items() if base_origins[n]!='mod_bbru_xbe_ru_1.0.0.zip'}
 r=run_case('baseline14',before,base_origins,[])
 if not r['checks_pass']:return 1
 samples=r['foreign_pattern_samples']
 if len(samples)!=4:raise ValueError('Baseline must produce exactly four foreign-pattern samples')
 r=run_case('joint17',author_members,author_origins,[{'input':k,'before':v} for k,v in samples.items()])
 if a.overlay_zip:run_case('joint18',members,origins,[{'input':k,'before':v} for k,v in samples.items()])
 if a.no_msu:run_case('missing-msu',members,origins,[],mode='no-msu')
 print('Receipt:',run/'receipt.json')
 return 0 if receipt['harness_checks_pass'] else 1
if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as error:
  if ACTIVE_RUN is not None:
   receipt_path=ACTIVE_RUN/'receipt.json'
   if receipt_path.exists():
    failed=json.loads(receipt_path.read_text(encoding='utf-8'));failed['run_complete']=False;failed['harness_checks_pass']=False
    receipt_path.write_text(json.dumps(failed,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
   (ACTIVE_RUN/'preflight-failure.json').write_text(json.dumps({'harness_checks_pass':False,'exception':type(error).__name__,'error':str(error)},indent=2)+'\n',encoding='utf-8')
  raise
