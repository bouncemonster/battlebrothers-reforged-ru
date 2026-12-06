#!/usr/bin/env python3
"""Build the Legends 19.4.23 Russian locale 0.1.29 from the accepted 0.1.28 ZIP."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

BASE_SHA = 'b1fd29c84159c3c6244b4ce6e75b21ae94e07a6f4e14cc75894a0473a226c938'
PRELOAD = 'scripts/!mods_preload/zzz_bbru_legends_ru.nut'
NEW = {
    'bbru/legends/background_group_data.nut': 'f05955eb2fffeffe7456d394bf8b6d9001b2d6006e65e623987c5f2626e11d83',
    'bbru/legends/background_group_text.nut': '3100088487d0e9d1c2df099619037e9a3f0630feab6e9ca1487cdd9cd8f92b2a',
}
PRELOAD_SHA = '689007e142228af10d8eaca61fa4becdf65783f0398b908d9293dda5fdd1c463'
ARCHIVE = 'mod_bbru_legends_ru-19.4.23-0.1.29.zip'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError(f'Unexpected SHA-256 for {path.name}: {sha(data)}')
    return data


def build(base, changes):
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(base)) as source, zipfile.ZipFile(output, 'w') as bundle:
        names = source.namelist()
        if len(set(names)) != 27 or len(names) != 27 or PRELOAD not in names or set(names) & set(NEW):
            raise ValueError('Unexpected base member list')
        for name in sorted(set(names) | set(changes)):
            content = changes[name] if name in changes else source.read(name)
            info = zipfile.ZipInfo(name, (2026, 12, 6, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def verify(base, archive):
    with zipfile.ZipFile(io.BytesIO(base)) as old, zipfile.ZipFile(io.BytesIO(archive)) as new:
        if new.testzip() is not None or len(new.infolist()) != 29:
            raise ValueError('Invalid output ZIP or wrong member count')
        added = sorted(set(new.namelist()) - set(old.namelist()))
        if added != sorted(NEW) or set(old.namelist()) - set(new.namelist()):
            raise ValueError('Output member set differs from requested change')
        changed = [p for p in old.namelist() if old.read(p) != new.read(p)]
        if changed != [PRELOAD]:
            raise ValueError(f'Unexpected changed members: {changed}')
        unchanged = [p for p in old.namelist() if p != PRELOAD]
        members = [{'path':p, 'bytes':new.getinfo(p).file_size, 'sha256':sha(new.read(p))} for p in new.namelist()]
    return {'schema':1, 'candidate':'Legends030', 'module_version':'0.1.29', 'game_mod':'Legends 19.4.23',
            'base_sha256':BASE_SHA, 'sha256':sha(archive), 'bytes':len(archive), 'member_count':len(members),
            'added_members':added, 'changed_members':changed, 'unchanged_members':unchanged, 'members':members}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True, type=Path)
    parser.add_argument('--members', required=True, type=Path, help='Directory containing the two new .nut files')
    parser.add_argument('--preload', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path, help='New output directory')
    args = parser.parse_args()
    base = read_pinned(args.base, BASE_SHA)
    changes = {PRELOAD:read_pinned(args.preload,PRELOAD_SHA)}
    changes.update({name:read_pinned(args.members/Path(name).name,expected) for name,expected in NEW.items()})
    archive = build(base, changes)
    receipt = verify(base,archive)
    args.output.mkdir()
    (args.output/ARCHIVE).write_bytes(archive)
    (args.output/'build.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{ARCHIVE}  {len(archive)} bytes  SHA-256 {receipt["sha256"]}')


if __name__ == '__main__':
    main()
