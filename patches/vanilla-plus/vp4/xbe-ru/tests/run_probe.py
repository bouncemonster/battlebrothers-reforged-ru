"""Exercise missing XBE Russian output using the exact VP3 dependencies.

Run against the prior VP3 source harness and ten pinned archives. Synthetic
game services are inherited from that harness; this is not native game QA.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vp3', type=Path, required=True)
    parser.add_argument('--sq', type=Path, required=True)
    parser.add_argument('--module', type=Path)
    parser.add_argument('--cases', type=Path)
    parser.add_argument('--inventory', action='store_true')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((args.vp3/'final-source/manifest.json').read_text(encoding='utf-8-sig'))
    components = ['legacy','modern','msu','stdlib','rosetta','camps','xbe','background','hackperks','ice']
    inputs = {}
    for component, item in zip(components, manifest['files'], strict=True):
        path = args.vp3/'inputs'/item['file']
        if sha(path) != item['sha256']:
            raise ValueError(f'Input changed: {path.name}')
        inputs[component] = path
    spec = importlib.util.spec_from_file_location('vp3_compat', args.vp3/'final-source/run_compat.py')
    compatibility = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compatibility)
    if args.module:
        inputs['xbe_ru'] = args.module
    harness = (args.vp3/'final-source/harness.nut').read_text(encoding='utf-8-sig')
    probe = '' if args.inventory else Path(__file__).with_name('probe.nut').read_text(encoding='utf-8')
    cases = [] if args.cases is None else json.loads(args.cases.read_text(encoding='utf-8'))
    if args.inventory:
        probe += r'''
local jsonString = function(value) {
    local result = "\"";
    for (local i=0; i<value.len(); i++) {
        local c=value.slice(i,i+1);
        if (c=="\"") result+="\\\"";
        else if (c=="\\") result+="\\\\";
        else if (c=="\n") result+="\\n";
        else if (c=="\r") result+="\\r";
        else if (c=="\t") result+="\\t";
        else result+=c;
    }
    return result+"\"";
};
'''
    for i, case in enumerate(cases):
        value = json.dumps(case['input'], ensure_ascii=False)
        expected = json.dumps(case['expected_ru'], ensure_ascii=False)
        probe += '\n{local value = '+value+'; local got = ::Rosetta.translate(value);'
        if args.inventory:
            probe += ' print("CASE '+str(i)+' " + (got == value ? "missing" : "translated") + " " + (got == '+expected+' ? "expected" : "other") + "\\n"); print("VALUE '+str(i)+' " + jsonString(got) + "\\n");}\n'
        else:
            probe += ' if (got != '+expected+') throw "Translation case '+str(i)+' differs: " + got;'
            probe += ' ::Rosetta.activate(null); if (::Rosetta.translate(value) != value) throw "Disabled translation case '+str(i)+' changed English"; ::Rosetta.activate("ru");'
            probe += ' print("PASS Translation case '+str(i)+' and disabled locale\\n");}\n'
    if args.module:
        marker = '    ::include("scripts/!mods_preload/mod_backgrounds_and_events");\n'
        if harness.count(marker) != 1:
            raise ValueError('VP3 preload location changed')
        harness = harness.replace(marker, marker+'    ::include("scripts/!mods_preload/mod_bbru_xbe_ru");\n')
    marker = '}\ntry{run();'
    if harness.count(marker) != 1:
        raise ValueError('VP3 test boundary changed')
    harness = harness.replace(marker, probe+'\n'+marker)
    with tempfile.TemporaryDirectory(prefix='bbru-xbe-ru-') as name:
        work = Path(name)
        hashes, origins, input_meta = compatibility.collect(inputs, work)
        (work/'harness.nut').write_text(harness, encoding='utf-8')
        result = subprocess.run([str(args.sq.resolve()), '-d', 'harness.nut', 'paired'], cwd=work,
                                capture_output=True, timeout=60)
        output = result.stdout.decode('utf-8', 'replace')
        stderr = result.stderr.decode('utf-8', 'replace')
        actual = {int(line.split(' ', 2)[1]): json.loads(line.split(' ', 2)[2])
                  for line in output.splitlines() if line.startswith('VALUE ')}
        receipt = {'schema':1, 'scope':'standalone Squirrel; exact VP3 ZIPs; synthetic engine services',
                   'module':None if args.module is None else str(args.module),
                   'sq_sha256':sha(args.sq), 'inputs':input_meta,
                   'harness_sha256':hashlib.sha256(harness.encode()).hexdigest(),
                   'exit':result.returncode,
                   'pass':result.returncode == 0 and 'SUITE PASS paired' in output.splitlines() and not stderr,
                   'checks':[line[5:] for line in output.splitlines() if line.startswith('PASS ')],
                   'cases': [dict(cases[int(line.split()[1])], actual=actual[int(line.split()[1])], result=line.split()[2], expected_match=line.split()[3] == 'expected')
                             for line in output.splitlines() if line.startswith('CASE ')],
                   'output':output, 'stderr':stderr}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key:receipt[key] for key in ['pass','exit','stderr']}))
    print('\n'.join(output.splitlines()[-12:]))
    return 0 if receipt['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
