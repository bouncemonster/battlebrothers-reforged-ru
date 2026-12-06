#!/usr/bin/env python3
"""Build the independent Legends029 locale from the exact accepted Legends028 ZIP."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

BASE_SHA = '9391e5e0325c537fe063afda03405fecefe22aa0a2b03c07f2bc55bae8f89ddf'
PRELOAD = 'scripts/!mods_preload/zzz_bbru_legends_ru.nut'
MEMBERS = ['perk_text_bindings.nut', 'perk_text_data.nut', 'perk_tree_data.nut',
           'perk_groups.nut', 'perk_tree.nut', 'perk_text.nut']


def sha(b):
    return hashlib.sha256(b).hexdigest()


def build(base, changes):
    stream = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(base)) as source, zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as target:
        assert len(source.namelist()) == len(set(source.namelist())) == 21
        assert source.testzip() is None
        for name in sorted(set(source.namelist()) | set(changes)):
            data = changes[name] if name in changes else source.read(name)
            info = zipfile.ZipInfo(name, (2026, 12, 6, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            target.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True, type=Path)
    parser.add_argument('--members', required=True, type=Path)
    parser.add_argument('--preload', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    original = args.base.read_bytes()
    assert sha(original) == BASE_SHA
    changes = {PRELOAD: args.preload.read_bytes()}
    changes.update({'bbru/legends/' + n: (args.members / n).read_bytes() for n in MEMBERS})
    assert b'Version = "0.1.28"' in changes[PRELOAD]
    for data in changes.values():
        assert not data.startswith(b'\xef\xbb\xbf')
        data.decode('utf-8')
    body = build(original, changes)
    assert body == build(original, changes)
    with zipfile.ZipFile(io.BytesIO(body)) as z, zipfile.ZipFile(io.BytesIO(original)) as old:
        assert z.testzip() is None and len(z.namelist()) == 27
        unchanged = [n for n in old.namelist() if z.read(n) == old.read(n)]
        changed = [n for n in old.namelist() if z.read(n) != old.read(n)]
        assert len(unchanged) == 20 and changed == [PRELOAD]
        added = sorted(set(z.namelist()) - set(old.namelist()))
        assert added == sorted('bbru/legends/' + n for n in MEMBERS)
        manifest = [{'path': n, 'bytes': len(z.read(n)), 'sha256': sha(z.read(n))} for n in z.namelist()]
    args.output.mkdir()
    archive = args.output / 'mod_bbru_legends_ru-19.4.23-0.1.28.zip'
    archive.write_bytes(body)
    receipt = {'schema': 1, 'round': 487, 'candidate': 'Legends029', 'module_version': '0.1.28',
               'base_sha256': BASE_SHA, 'sha256': sha(body), 'bytes': len(body), 'member_count': 27,
               'added_members': added, 'changed_members': changed, 'unchanged_members': unchanged,
               'members': manifest, 'deterministic_rebuild': True, 'native_verified': False,
               'source_fields': 749, 'registered_fields': 750, 'template_fields': 100, 'group_labels': 118}
    (args.output / 'build.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: receipt[k] for k in ['sha256', 'bytes', 'member_count', 'deterministic_rebuild']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
