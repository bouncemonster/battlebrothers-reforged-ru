"""Exercise the exact VP5 private bundle with real pinned loaders and bounded game services.

This never launches or installs Battle Brothers. Outputs contain private source extracts;
keep --output outside Git. A new baseline excludes only our XBE translation archive.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
VP4 = ROOT.parent.parent / 'vp4'
XBE_RU = 'mod_bbru_xbe_ru_1.0.0.zip'
SCRIPT_ROOTS = {'scripts', 'msu', 'modern_hooks', 'stdlib', 'rosetta', 'hackflows',
                'camps_and_artifacts', 'background_perks', 'hackflows_perks', 'retinue_ups', 'mod_stronghold'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def safe_members(archive):
    seen = set()
    if sum(info.file_size for info in archive.infolist()) > 128 * 1024**2:
        raise ValueError('Expanded ZIP exceeds 128 MiB')
    for info in archive.infolist():
        name = PurePosixPath(info.filename)
        raw = info.filename[:-1] if info.is_dir() else info.filename
        if (not raw or name.is_absolute() or raw != name.as_posix() or '..' in name.parts
                or ':' in raw or '\\' in raw or '\0' in raw or info.flag_bits & 1
                or stat.S_ISLNK(info.external_attr >> 16) or raw.casefold() in seen):
            raise ValueError('Unsafe or duplicate member: ' + info.filename)
        seen.add(raw.casefold())
        if not info.is_dir():
            yield raw, archive.read(info)


def package_inputs(path, digest):
    raw = path.read_bytes()
    if len(raw) > 32*1024**2 or sha(raw) != digest:
        raise ValueError('Private package identity mismatch')
    with ZipFile(io.BytesIO(raw)) as archive:
        package = dict(safe_members(archive))
    profile = json.loads(package['profile.json'])
    if profile['profile'] != 'VP5' or len(profile['files']) != 16:
        raise ValueError('Expected exactly 16 archives in VP5')
    rows = profile['files']
    if len({r['file'] for r in rows}) != 16:
        raise ValueError('Duplicate archive identity')
    prior = json.loads((VP4 / 'manifest.json').read_bytes())['files']
    current = {r['file']: r['sha256'] for r in rows}
    if any(current.get(r['file']) != r['sha256'] for r in prior):
        raise ValueError('One of the 15 pinned VP4 archives changed')
    if {n for n in package if n.startswith('mods/')} != {'mods/'+r['file'] for r in rows}:
        raise ValueError('Undeclared or missing payload archive')
    result = []
    for row in rows:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+\.zip', row['file']):
            raise ValueError('Unsafe archive name')
        body = package['mods/'+row['file']]
        if sha(body) != row['sha256']:
            raise ValueError('Archive SHA mismatch: '+row['file'])
        result.append((row, body))
    return result


def collect(entries, work):
    hashes, origins, overlays, js, script_index = {}, {}, [], {}, set()
    all_names = {}
    for row, body in entries:
        with ZipFile(io.BytesIO(body)) as archive:
            for name, data in safe_members(archive):
                folded = name.casefold()
                if folded in all_names and all_names[folded] != (name, sha(data)):
                    raise ValueError('Conflicting virtual member: '+name)
                all_names[folded] = (name, sha(data))
                if name.endswith('.js'):
                    js[name] = data
                    script_index.add(name[:-3])
                if not name.endswith('.nut'):
                    continue
                if PurePosixPath(name).parts[0] not in SCRIPT_ROOTS or name in hashes:
                    raise ValueError('Unexpected or duplicate Squirrel source: '+name)
                target = work/'vfs'/name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                hashes[name], origins[name] = sha(data), row['file']
                script_index.add(name[:-4])
                if name.startswith('scripts/!mods_preload/') and row['file'] in {
                        'mod_bbru_vp4_fixes_1.0.0.zip', XBE_RU}:
                    overlays.append(name[:-4])
                if name == 'scripts/!mods_preload/mod_stronghold.nut':
                    overlays.append(name[:-4])
    (work/'index.nut').write_text('return '+json.dumps(sorted(script_index))+';\n', encoding='utf-8')
    troops = set()
    for path in (work/'vfs/camps_and_artifacts/config').glob('spawnlist*.nut'):
        troops.update(re.findall(r'World\.Spawn\.Troops\.(\w+)', path.read_text(encoding='utf-8-sig')))
    (work/'troops.nut').write_text('return '+json.dumps(sorted(troops))+';\n', encoding='utf-8')
    return hashes, origins, sorted(overlays), js


def run(command, work, name, input_bytes=None):
    env = dict(os.environ, TZ='UTC', PYTHONDONTWRITEBYTECODE='1')
    try:
        result = subprocess.run(command, cwd=work, input=input_bytes, capture_output=True, timeout=60, env=env)
        out, err, code, timeout = result.stdout, result.stderr, result.returncode, False
    except subprocess.TimeoutExpired as e:
        out, err, code, timeout = e.stdout or b'', e.stderr or b'', None, True
    (work/(name+'.stdout.log')).write_bytes(out)
    (work/(name+'.stderr.log')).write_bytes(err)
    return {'command':list(map(str, command)), 'exit_code':code, 'timeout':timeout,
            'stdout_sha256':sha(out), 'stderr_sha256':sha(err), 'stderr_bytes':len(err)}, out.decode('utf-8','replace'), err


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--package-sha256', required=True)
    p.add_argument('--sq', type=Path, required=True)
    p.add_argument('--sq-sha256', required=True)
    p.add_argument('--node', type=Path, required=True)
    p.add_argument('--corpus', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    sq, node = args.sq.resolve(strict=True), args.node.resolve(strict=True)
    if sha(sq.read_bytes()) != args.sq_sha256:
        raise ValueError('Squirrel binary identity mismatch')
    entries = package_inputs(args.package.resolve(strict=True), args.package_sha256)
    lock = json.loads((VP4/'vm/inputs.json').read_bytes())['localization_corpus']
    corpus_bytes = args.corpus.read_bytes()
    if sha(corpus_bytes) != lock['sha256']:
        raise ValueError('Pinned private XBE corpus mismatch')
    cases = json.loads(corpus_bytes)
    if len(cases) != lock['case_count'] or len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Invalid XBE corpus')
    work = args.output.resolve()
    work.mkdir(parents=True, exist_ok=False)
    sources = [ROOT/'harness.nut', ROOT/'checks_xbe.nut', VP4/'vm/checks_vp4.nut', VP4/'vm/checks_curse.nut']
    for source in sources:
        shutil.copyfile(source, work/source.name)
    (work/'xbe_cases.nut').write_text('return '+json.dumps(cases, ensure_ascii=False)+';\n', encoding='utf-8')
    (work/'xbe_baseline.nut').write_text('return [];\n', encoding='utf-8')
    receipt = {'schema':1, 'profile':'VP5', 'scope':'Pinned loader and addon code with bounded real MSU services and synthetic engine; no Battle Brothers/Coherent',
        'native_game_verified':False, 'installed':False, 'save_load_verified':False, 'compatibility_certified':False,
        'package_sha256':args.package_sha256, 'sq_sha256':args.sq_sha256, 'node_sha256':sha(node.read_bytes()),
        'runner_sha256':sha(Path(__file__).read_bytes()), 'harness_sha256':{s.name:sha(s.read_bytes()) for s in sources},
        'input_archives':[r for r,b in entries], 'vp4_archives_preserved':15, 'corpus_sha256':lock['sha256'],
        'synthetic_boundaries':['GameInfo, Time, Const enum/data and RNG', 'IO discovery/include and engine new/inherit',
            'registered class prototypes, World/Tactical and DOM/SQ transports', 'MSU bootstrap narrowed to real registry/mod/settings/tooltips/keybinds; unrelated add-ons register sinks',
            'Stronghold screen prototype loaded without native create/Coherent connection; JS registration is not browser execution order'],
        'scenarios':{}, 'consumers':{}}
    baseline = []
    for label in ('baseline15', 'candidate16'):
        selected_entries = [entry for entry in entries if label=='candidate16' or entry[0]['file']!=XBE_RU]
        hashes, origins, selected, js = collect(selected_entries, work)
        receipt['collected_source_count'] = len(hashes)
        (work/'overlay_preloads.nut').write_text('return '+json.dumps(selected)+';\n', encoding='utf-8')
        stats, text, err = run([str(sq), '-d', 'harness.nut', 'paired'], work, label)
        lines=text.splitlines();used=sorted({line[5:] for line in lines if line.startswith('READ ')})
        stats.update(checks=[line[5:] for line in lines if line.startswith('PASS ')],
            errors=[line for line in lines if line.startswith('ERROR ')],
            input_archive_count=15 if label=='baseline15' else 16,
            excluded_archive=XBE_RU if label=='baseline15' else None,
            foreign_pattern_samples={line.split('\t',2)[1]:line.split('\t',2)[2] for line in lines if line.startswith('PATTERN SAMPLE\t')},
            executed_members={name:{'archive':origins[name], 'sha256':hashes[name]} for name in used},
            executed_member_count=len(used), checks_pass=stats['exit_code']==0 and not err and 'SUITE PASS paired' in lines and 'SUITE FAIL' not in text and not any(line.startswith('ERROR ') for line in lines))
        receipt['scenarios'][label]=stats
        json_write(work/'results.json', receipt)
        if not stats['checks_pass']:
            print(label,'FAIL',text[-1200:],err.decode('utf-8','replace')[-1200:]);return 1
        if label=='baseline15':
            baseline=[{'input':key,'before':value} for key,value in stats['foreign_pattern_samples'].items()]
            if len(baseline)!=4: raise ValueError('Expected four baseline translation samples')
            (work/'xbe_baseline.nut').write_text('return '+json.dumps(baseline, ensure_ascii=False)+';\n', encoding='utf-8')
        print(label,'PASS',len(stats['checks']),'checks',len(used),'executed sources')
    tests=ROOT.parent/'tests';consumer=work/'consumers';consumer.mkdir()
    roster_path=consumer/'roster.js';roster_path.write_bytes(js['ui/mods/stronghold_ui_modules/stronghold_screen_roster_dialog_module.js'])
    commands = [('hero_ui',[str(node),str(tests/'roster.js'),str(roster_path)],None,'GUARD_PASS'),
        ('sidebar',[str(node),str(tests/'sidebar.js')],json.dumps({'en':js['ui/mods/const/stronghold_text.js'].decode(),
            'ru':js['ui/mods/const/bbru_stronghold_text_ru.js'].decode(),'screen':js['ui/mods/stronghold_screen.js'].decode()}).encode(),'assertions'),
        ('hero_backend',[str(sq),str(tests/'roster.nut'),str(work/'vfs/scripts/ui/screens/stronghold/modules/stronghold_screen_roster_module.nut'),'protected',
            str(work/'vfs/scripts/scenarios/world/hackflows/paladin_commander_scenario.nut'),str(work/'vfs/scripts/scenarios/world/hackflows/treasure_hunters_scenario.nut')],None,'BACKEND_GUARD_PASS 18 checks'),
        ('faction_restore',[str(sq),str(tests/'faction.nut'),str(work/'vfs/mod_stronghold/hooks/faction_action.nut')],None,'FACTION_RESTORE_PASS 124 checks')]
    for label,command,stdin,marker in commands:
        stats,text,err=run(command,work,label,stdin)
        stats['checks_pass']=stats['exit_code']==0 and not err and marker in text
        stats['summary']=text.strip()
        receipt['consumers'][label]=stats
        print(label,'PASS' if stats['checks_pass'] else 'FAIL')
    receipt['checks_pass']=all(x['checks_pass'] for x in receipt['scenarios'].values()) and all(x['checks_pass'] for x in receipt['consumers'].values())
    receipt['consumer_source_sha256']={s.name:sha(s.read_bytes()) for s in tests.iterdir() if s.is_file()}
    json_write(work/'results.json',receipt)
    return 0 if receipt['checks_pass'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
