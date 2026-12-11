#!/usr/bin/env python3
"""Build Russian Legends origin introductions and the observed pause tooltip.

Only hash-bound display literals change. No game is launched or installed.
"""

import argparse
from collections import Counter
from copy import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
INTRO_PREFIX = 'scripts/events/events/legends/scenario/'
TOOLTIP = 'mod_legends/hooks/ui/screens/tooltip/tooltip_events.nut'
TOKEN = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|@"(?:""|[^"])*"|"(?:\\.|[^"\\])*"')
PLACEHOLDER = re.compile(r'%[A-Za-z_][A-Za-z_0-9]*%')
PRINTF = re.compile(r'%(?:\d+\$)?[-+#0 ]*\d*(?:\.\d+)?[sdif]')
MARKUP = re.compile(r'\[/?[^\]]+\]|[{}|]')
IMAGE = re.compile(r'\[img\].*?\[/img\]')
METADATA = ('filename', 'date_time', 'compress_type', 'comment', 'extra', 'create_system',
            'create_version', 'extract_version', 'flag_bits', 'volume', 'internal_attr', 'external_attr')
EXPECTED = {
    '20.0.4': {
        'core_sha256': '3c51f17bec4a204b50440d240f55ab0dac6dee1ec0a5512f04a4a6bd0e69aef2',
        'core_bytes': 8096451,
        'companion_sha256': 'e399285aef8b9c1e2808bece12557ecf532aa8ffbc9d64331af9ba15f8b1883e',
    },
    '20.0.5': {
        'core_sha256': 'cbc7f7a7c4f0a6c52adbb762aa4d55ef3a2b466b49becd7927cb1600e9083e1c',
        'core_bytes': 8120237,
        'companion_sha256': '52fc05c3916b39cb1bc2ffb528a221b5afceaa768cff11bbd626e32d385d89f3',
    },
}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def strings(source):
    result = []
    for match in TOKEN.finditer(source):
        raw = match.group()
        if raw.startswith('/'):
            continue
        value = raw[2:-1].replace('""', '"') if raw.startswith('@') else json.loads(raw.replace("\\'", "'"))
        result.append({'start': match.start(), 'end': match.end(), 'value': value,
                       'line': source.count('\n', 0, match.start()) + 1})
    return result


def text_check(english, russian, context):
    require(isinstance(russian, str) and re.search('[А-Яа-яЁё]', russian) and russian != english,
            'Missing Russian text: ' + context)
    require(not any(ord(char) < 32 and char != '\n' for char in russian),
            'Unexpected control character: ' + context)
    require(Counter(PLACEHOLDER.findall(english)) == Counter(PLACEHOLDER.findall(russian)),
            'Placeholder count changed: ' + context)
    require(re.findall(r'%SPEECH_[A-Z]+%', english) == re.findall(r'%SPEECH_[A-Z]+%', russian),
            'Speech marker order changed: ' + context)
    require(english.count('%') == russian.count('%'), 'Percent count changed: ' + context)
    require(PRINTF.findall(PLACEHOLDER.sub('', english)) == PRINTF.findall(PLACEHOLDER.sub('', russian)),
            'Format arguments changed: ' + context)
    require(MARKUP.findall(english) == MARKUP.findall(russian), 'Markup/variant structure changed: ' + context)
    require(IMAGE.findall(english) == IMAGE.findall(russian), 'Inline image changed: ' + context)
    require(Counter(re.findall(r'\d+', PLACEHOLDER.sub('', english))) ==
            Counter(re.findall(r'\d+', PLACEHOLDER.sub('', russian))), 'Numeric content changed: ' + context)


def visible_indices(source, tokens):
    """The exact intro family uses Text/Title and five named story fragments."""
    result = set()
    for index, token in enumerate(tokens):
        if (re.search(r'(?:\bText|\bTitle|\bintroText\d+)\s*=\s*$', source[:token['start']])
                and IMAGE.sub('', token['value']).strip()):
            result.add(index)
    return result


def translate(raw, record):
    path = record['path']
    require(len(raw) == record['source_bytes'] and digest(raw) == record['source_sha256'],
            'Source member changed: ' + path)
    source = raw.decode('utf-8')
    tokens = strings(source)
    rows = record['translations']
    indices = [row['token_index'] for row in rows]
    require(indices == sorted(set(indices)) and all(type(i) is int and 0 <= i < len(tokens) for i in indices),
            'Invalid/duplicate/out-of-order literal binding: ' + path)
    if path == TOOLTIP:
        require(indices == [1364, 1366], 'Unexpected tooltip change scope')
        start = source.index('case "world-screen.topbar.TimePauseButton":')
        end = source.index('case "world-screen.topbar.TimeNormalButton":', start)
        require(all(start < tokens[i]['start'] < end for i in indices), 'Wrong tooltip consumer')
        require([tokens[i]['value'] for i in indices] == ['Pause (Spacebar)', 'Pause the game.'],
                'Observed English pause text changed')
        require([row['russian'] for row in rows] == ['Пауза (Пробел)', 'Приостановить игру.'],
                'Pause shortcut label changed')
    else:
        require(set(indices) == visible_indices(source, tokens), 'Incomplete introduction UI coverage: ' + path)

    parts, position = [], 0
    for row in rows:
        token = tokens[row['token_index']]
        require(token['line'] == row['source_line']
                and digest(token['value'].encode()) == row['source_value_sha256'],
                'Source literal changed: ' + path + ':' + str(token['line']))
        text_check(token['value'], row['russian'], path + ':' + str(token['line']))
        if token['value'] == 'The ':
            require(row['russian'] == 'Отряд ', 'Dynamic company-title boundary changed')
        if path.endswith('/legend_escaped_slaves_intro_event.nut') and row['token_index'] in [2, 3, 4, 5]:
            require(row['russian'].startswith('\n\n'), 'Concatenated story paragraph boundary changed')
        parts.extend([source[position:token['start']], json.dumps(row['russian'], ensure_ascii=False)])
        position = token['end']
    parts.append(source[position:])
    target = ''.join(parts)
    revised = strings(target)
    require(len(revised) == len(tokens), 'Literal count changed: ' + path)
    replacements = {row['token_index']: row['russian'] for row in rows}
    previous_original = previous_revised = 0
    for index, (original, changed) in enumerate(zip(tokens, revised)):
        require(source[previous_original:original['start']] == target[previous_revised:changed['start']],
                'Executable code/comment bytes changed: ' + path)
        if index in replacements:
            require(changed['value'] == replacements[index], 'Translation round-trip failed: ' + path)
        else:
            require(source[original['start']:original['end']] == target[changed['start']:changed['end']],
                    'Unselected literal changed: ' + path)
        previous_original, previous_revised = original['end'], changed['end']
    require(source[previous_original:] == target[previous_revised:], 'Trailing code/comment bytes changed: ' + path)
    output = target.encode('utf-8')
    return output, {
        'path': path, 'before_sha256': digest(raw), 'after_sha256': digest(output),
        'before_bytes': len(raw), 'after_bytes': len(output), 'translated_literals': len(rows),
        'all_other_bytes_unchanged': True,
    }


def validate_archive(archive):
    names = archive.namelist()
    require(names and len(names) == len(set(names)) and archive.testzip() is None, 'Invalid ZIP inventory/CRC')
    for name in names:
        relative = PurePosixPath(name)
        require(not relative.is_absolute() and '..' not in relative.parts and '\\' not in name
                and ':' not in name and '\x00' not in name, 'Unsafe ZIP member')


def build(version, core_path, companion_path, output_dir, data_path=HERE / 'translations.json'):
    require(not output_dir.exists(), 'Output already exists; choose a fresh directory')
    recipe_raw = data_path.read_bytes()
    data = json.loads(recipe_raw)
    require(data['schema'] == 'bbru-legends-origin-intros-v1' and data['batch'] == 'origin-intros-r1'
            and data['versions'] == EXPECTED, 'Unexpected recipe schema or supported inputs')
    pin = EXPECTED[version]
    core_raw, companion_raw = core_path.read_bytes(), companion_path.read_bytes()
    require(len(core_raw) == pin['core_bytes'] and digest(core_raw) == pin['core_sha256'], 'Unsupported core input')
    require(digest(companion_raw) == pin['companion_sha256'], 'Unsupported map/font companion input')
    records = data['records']
    require(len(records) == 24 and len({r['path'] for r in records}) == 24, 'Expected 24 unique resources')
    require(sum(len(r['translations']) for r in records) == 80, 'Expected 80 display literals')
    with ZipFile(BytesIO(core_raw)) as core, ZipFile(BytesIO(companion_raw)) as companion:
        validate_archive(core)
        validate_archive(companion)
        intro_members = {name for name in core.namelist() if name.startswith(INTRO_PREFIX)
                         and name.endswith('_intro_event.nut') and len(name.split('/')) == 6}
        require(len(intro_members) == 23 and {r['path'] for r in records} == intro_members | {TOOLTIP},
                'Unexpected origin/tooltip resource inventory')
        changes, checks = {}, []
        for record in records:
            require(record['path'] not in companion.namelist(), 'Companion already overrides this resource')
            raw, check = translate(core.read(record['path']), record)
            changes[record['path']] = raw
            checks.append(check)
        buffer = BytesIO()
        with ZipFile(buffer, 'w') as archive:
            archive.comment = core.comment
            for entry in core.infolist():
                copied = copy(entry)
                archive.writestr(copied, changes.get(entry.filename, core.read(entry)))
                copied.external_attr = entry.external_attr
        output = buffer.getvalue()
        with ZipFile(BytesIO(output)) as verified:
            validate_archive(verified)
            require(verified.namelist() == core.namelist() and verified.comment == core.comment,
                    'Archive inventory/order/comment changed')
            actual_changes = set()
            for before, after in zip(core.infolist(), verified.infolist()):
                require(all(getattr(before, field) == getattr(after, field) for field in METADATA),
                        'Archive member metadata changed: ' + before.filename)
                expected = changes.get(before.filename, core.read(before))
                require(verified.read(after) == expected, 'Written member readback differs: ' + before.filename)
                if core.read(before) != verified.read(after):
                    actual_changes.add(before.filename)
            require(actual_changes == set(changes), 'Unexpected archive content delta')
        report = {
            'schema': 'bbru-legends-origin-intros-build-v1', 'status': 'SOURCE_BUILD_VERIFIED',
            'batch': data['batch'], 'version': version, 'input_core_sha256': digest(core_raw),
            'input_companion_sha256': digest(companion_raw), 'dataset_sha256': digest(recipe_raw),
            'builder_sha256': digest(Path(__file__).read_bytes()), 'output_core_sha256': digest(output),
            'output_core_bytes': len(output), 'changed_members': len(changes),
            'unchanged_members': len(core.namelist()) - len(changes), 'coverage': data['coverage'],
            'all_gameplay_code_comments_and_unselected_literals_preserved': True,
            'all_existing_camp_event_and_loading_tip_resources_preserved': True,
            'companion_and_map_fonts_changed': False, 'native_game_started': False,
            'installed': False, 'full_translation_claim': False,
            'squirrel_compilation': 'pending scoped offline compilation', 'members': checks,
        }
    output_dir.mkdir(parents=True, exist_ok=False)
    filename = 'mod_legends-' + version + '-bbru-origin-intros-r1.zip'
    (output_dir / filename).write_bytes(output)
    require(digest((output_dir / filename).read_bytes()) == report['output_core_sha256'], 'Written ZIP hash differs')
    for path, body in changes.items():
        target = output_dir / 'compile-inputs' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    (output_dir / 'build-receipt.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', choices=sorted(EXPECTED), required=True)
    parser.add_argument('--core', type=Path, required=True)
    parser.add_argument('--companion', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--data', type=Path, default=HERE / 'translations.json')
    args = parser.parse_args()
    report = build(args.version, args.core, args.companion, args.out, args.data)
    print(json.dumps({key: value for key, value in report.items() if key != 'members'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
