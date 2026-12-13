#!/usr/bin/env python3
"""Build separate localized Legends 20.0.6 archives from reviewed inputs."""

import argparse
from contextlib import ExitStack
from copy import copy
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import stat
from zipfile import ZipFile
import zlib


HERE = Path(__file__).resolve().parent
MANIFEST_SHA256 = 'e533b47a28f5c1b1991fc28e28c5b0d560a792550228eb294a82edfff747b648'
CORE_OUTPUT = 'mod_legends-20.0.6-bbru-r1.zip'
COMPANION_OUTPUT = 'mod_bbru_legends_ru-20.0.6-r1.zip'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def pinned_archive(stack, path, pin):
    stream = stack.enter_context(path.open('rb'))
    require(stream.seek(0, 2) == pin['size'], f'Unexpected archive size: {path}')
    stream.seek(0)
    require(file_digest(stream, 'sha256').hexdigest() == pin['sha256'], f'Unexpected archive hash: {path}')
    archive = stack.enter_context(ZipFile(stream))
    names = archive.namelist()
    require(len(names) == len({name.casefold() for name in names}) == pin['entries'], f'Bad member inventory: {path}')
    for member in archive.infolist():
        name = member.filename.rstrip('/')
        parts = name.split('/')
        require(not {'', '.', '..'}.intersection(parts) and '\\' not in name and ':' not in name
                and not stat.S_ISLNK(member.external_attr >> 16), f'Unsafe member: {member.filename}')
    require(archive.testzip() is None, f'Archive CRC failed: {path}')
    return archive


def rewrite(archive, changes, unchanged_count):
    result = BytesIO()
    with ZipFile(result, 'w') as output:
        output.comment = archive.comment
        for entry in archive.infolist():
            content = changes[entry.filename] if entry.filename in changes else archive.read(entry)
            output.writestr(copy(entry), content)
    result.seek(0)
    with ZipFile(result) as checked:
        require(checked.namelist() == archive.namelist(), 'Output inventory or member order changed')
        require(checked.comment == archive.comment and checked.testzip() is None, 'Output archive comment or CRC changed unexpectedly')
        changed = set()
        for member in checked.namelist():
            old = archive.read(member)
            new = checked.read(member)
            require(new == changes.get(member, old), f'Output bytes mismatch: {member}')
            if old != new:
                changed.add(member)
        require(changed == set(changes) and len(checked.namelist()) - len(changed) == unchanged_count,
                'Unexpected output delta')
    return result.getvalue()


def transfer_members(old_author, old_russian, new_author, rows):
    expected = {row['path'] for row in rows}
    require(len(expected) == len(rows) == 76, 'Unexpected transfer list')
    require(set(old_author.namelist()) == set(old_russian.namelist()), '20.0.5 member sets disagree')
    actual = {name for name in old_author.namelist() if old_author.read(name) != old_russian.read(name)}
    require(actual == expected, '20.0.5 Russian input differs outside its expected transfer list')
    changes = {}
    for row in rows:
        member = row['path']
        old = old_author.read(member)
        new = new_author.read(member)
        localized = old_russian.read(member)
        require(old == new and digest(new) == row['source_sha256'], f'Author bytes differ: {member}')
        require(len(localized) == row['localized_bytes'] and digest(localized) == row['localized_sha256'],
                f'Russian member pin differs: {member}')
        changes[member] = localized
    return changes


def translate_escaped(new_author, policy, pipeline, dataset, pipeline_filename):
    require(digest(pipeline) == policy['pipeline_sha256'], 'Unexpected camp events builder revision')
    require(digest(dataset) == policy['data_sha256'], 'Unexpected Escaped Slaves translation revision')
    namespace = {'__name__': 'legends_camp_pipeline', '__file__': pipeline_filename}
    exec(compile(pipeline, pipeline_filename, 'exec'), namespace)
    records = json.loads(dataset)['records']
    require(len(records) == 2 and {record['path'] for record in records} == set(policy['members']),
            'Unexpected Escaped Slaves event list')
    changes = {}
    for record in records:
        member = record['path']
        pin = policy['members'][member]
        source = new_author.read(member)
        require(digest(source) == pin['before_sha256'] and not record['pronouns'], f'Unexpected event preimage: {member}')
        localized, _, _ = namespace['translate_member'](source, record, '20.0.5')
        require(digest(localized) == pin['after_sha256'], f'Event output differs from accepted source patch: {member}')
        changes[member] = localized
    return changes


def port_preload(archive, policy):
    member = policy['path']
    source = archive.read(member)
    require(digest(source) == policy['before_sha256'], 'Unexpected companion preload')
    before = source.splitlines(keepends=True)
    after = before.copy()
    for edit in policy['line_replacements']:
        index = edit['line'] - 1
        old = edit['before'].encode('utf-8')
        ending = before[index][len(old):]
        require(before[index] == old + ending and ending in (b'\n', b'\r\n'), 'Preload line preimage differs')
        after[index] = edit['after'].encode('utf-8') + ending
    require([index for index, (old, new) in enumerate(zip(before, after), 1) if old != new] == [12, 19, 20],
            'Companion gate changed outside its three dependency lines')
    return {member: b''.join(after)}


def assemble(args, config, pipeline, dataset):
    require(digest(config) == MANIFEST_SHA256, 'Unexpected port manifest')
    manifest = json.loads(config)
    pins = manifest['archives']

    with ExitStack() as stack:
        old = pinned_archive(stack, args.author_205, pins['official_205'])
        russian = pinned_archive(stack, args.ru_205, pins['baseline_205'])
        author = pinned_archive(stack, args.author_206, pins['new_core'])
        assets = pinned_archive(stack, args.assets_206, pins['new_assets'])
        companion = pinned_archive(stack, args.companion_205, pins['companion_205'])
        core_names, asset_names, companion_names = (set(archive.namelist()) for archive in (author, assets, companion))
        require(not (core_names & asset_names or core_names & companion_names or asset_names & companion_names),
                'Input archive members collide across the installed packages')
        require(set(manifest['required_new_ui']) <= core_names, 'New author UI is absent')
        moved = set(manifest['removed_core_now_in_assets'])
        require(moved <= asset_names and not moved & core_names, 'Unexpected inventory for the four author PNGs')

        core_changes = transfer_members(old, russian, author, manifest['transfer'])
        escaped = translate_escaped(author, manifest['escaped'], pipeline, dataset, str(args.pipeline))
        require(not core_changes.keys() & escaped.keys(), 'Escaped Slaves changes overlap the transferred members')
        core_changes.update(escaped)
        protected = set(manifest['required_new_ui']) | set(manifest['preserve_authored_changes'])
        require(protected <= core_names and not core_changes.keys() & protected, 'A protected author member would change')
        companion_changes = port_preload(companion, manifest['companion'])
        counts = manifest['expected']
        require(len(core_changes) == counts['core_changed'] and len(companion_changes) == counts['companion_changed'],
                'Unexpected number of changed files')
        core_bytes = rewrite(author, core_changes, counts['core_unchanged'])
        companion_bytes = rewrite(companion, companion_changes, counts['companion_unchanged'])

    sources = {f'{archive}/{name}': body for archive, changes in (('core', core_changes), ('companion', companion_changes))
               for name, body in changes.items() if PurePosixPath(name).suffix == '.nut'}
    archives = {CORE_OUTPUT: core_bytes, COMPANION_OUTPUT: companion_bytes}
    receipt = {
        'status': 'VERIFIED_IN_MEMORY' if args.verify_only else 'BUILT_AND_VERIFIED',
        'manifest_sha256': MANIFEST_SHA256,
        'inputs': {name: pin['sha256'] for name, pin in pins.items()},
        'counts': counts,
        'outputs': {name: {'bytes': len(body), 'sha256': digest(body)} for name, body in archives.items()},
        'assets': {'unchanged': True, 'file': pins['new_assets']['name'], 'sha256': pins['new_assets']['sha256']},
        'compile_inputs': {name: digest(body) for name, body in sorted(sources.items())},
        'zlib': zlib.ZLIB_RUNTIME_VERSION,
        'squirrel_compilation': 'pending',
        'installed': False,
        'native_verified': False,
    }
    return archives, sources, receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ('author-205', 'ru-205', 'author-206', 'assets-206', 'companion-205', 'pipeline', 'escaped-data'):
        parser.add_argument(f'--{label}', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, default=HERE / 'manifest.json')
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument('--out', type=Path)
    destination.add_argument('--verify-only', action='store_true')
    args = parser.parse_args(argv)
    if args.out is not None:
        require(not args.out.exists() and not args.out.is_symlink(), 'Output directory already exists')
    archives, sources, receipt = assemble(args, args.manifest.read_bytes(), args.pipeline.read_bytes(), args.escaped_data.read_bytes())
    if args.out is not None:
        args.out.mkdir(exist_ok=False)
        for name, body in archives.items():
            with (args.out / name).open('xb') as stream:
                stream.write(body)
            with (args.out / name).open('rb') as stream:
                require(file_digest(stream, 'sha256').hexdigest() == receipt['outputs'][name]['sha256'],
                        f'Written archive hash mismatch: {name}')
        for name, body in sources.items():
            target = args.out / 'compile-inputs' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(body)
        with (args.out / 'build-receipt.json').open('x', encoding='utf-8') as stream:
            json.dump(receipt, stream, indent=2)
            stream.write('\n')
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
