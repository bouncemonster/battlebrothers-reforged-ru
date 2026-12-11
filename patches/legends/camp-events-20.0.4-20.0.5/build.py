#!/usr/bin/env python3
"""Translate pinned Legends event resources; create a new core ZIP without installation."""

import argparse
from collections import Counter
from copy import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
TOKEN = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|@"(?:""|[^"])*"|"(?:\\.|[^"\\])*"')
PLACEHOLDER = re.compile(r'%[A-Za-z_][A-Za-z_0-9]*%')
PRINTF = re.compile(r'%(?:\d+\$)?[-+#0 ]*\d*(?:\.\d+)?[sdif]')
MARKUP = re.compile(r'\[/?[^\]]+\]|[{}|]')
PRONOUN = re.compile(r'%((?:[Tt]hey|[Tt]hem|[Tt]heir|[Tt]heirs|[Tt]hemselves|[Pp]erson|[Ss]ibling)(?:_\w+)?)%')
MARKER = '// BBRU camp-events-r1: local display variables only.'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def string_tokens(source):
    result = []
    for match in TOKEN.finditer(source):
        raw = match.group()
        if raw.startswith('/'):
            continue
        value = raw[2:-1].replace('""', '"') if raw.startswith('@') else json.loads(raw.replace("\\'", "'"))
        result.append({'start': match.start(), 'end': match.end(), 'value': value,
                       'line': source.count('\n', 0, match.start()) + 1})
    return result


def code_skeleton(source):
    """Keep every byte of executable syntax outside string/comment lexemes."""
    return TOKEN.sub(lambda match: '<COMMENT>' if match.group().startswith('/') else '<STRING>', source)


def validate_text(english, russian, removed, context):
    require(isinstance(russian, str) and russian and russian != english, 'Empty/unchanged translation: ' + context)
    require('\x00' not in russian and '\r' not in russian, 'Invalid translation character: ' + context)
    original = Counter(PLACEHOLDER.findall(english))
    removed_count = Counter(removed)
    require(all(PRONOUN.fullmatch(value) for value in removed), 'Only explicit pronoun removal is permitted: ' + context)
    require(not (removed_count - original), 'Removal does not exist in source: ' + context)
    require(original - removed_count == Counter(PLACEHOLDER.findall(russian)), 'Placeholder mismatch: ' + context)
    # Named placeholders are not printf directives.
    require(PRINTF.findall(PLACEHOLDER.sub('', english)) == PRINTF.findall(PLACEHOLDER.sub('', russian)),
            'Format argument sequence changed: ' + context)
    require(MARKUP.findall(english) == MARKUP.findall(russian), 'Markup/variant structure changed: ' + context)
    require(Counter(re.findall(r'\d+', PLACEHOLDER.sub('', english))) ==
            Counter(re.findall(r'\d+', PLACEHOLDER.sub('', russian))), 'Numeric content changed: ' + context)
    # Partial color tags occur across separate literals and expressions.
    require(english.count('[color=') == russian.count('[color='), 'Partial color markup changed: ' + context)


def pronoun_fragment(rows, newline):
    if not rows:
        return ''
    entries = []
    seen = set()
    for row in rows:
        key, actor, forms = row['key'], row['actor_field'], row['forms']
        require(key not in seen and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', key), 'Duplicate/invalid pronoun key')
        require(re.fullmatch(r'[A-Za-z][A-Za-z0-9]*', actor) is not None, 'Invalid actor field')
        require(len(forms) == 3 and all(isinstance(value, str) and value for value in forms), 'Invalid gender forms')
        seen.add(key)
        entries.append('\t\t\t[' + json.dumps(key) + ', this.m.' + actor + ', ' + json.dumps(forms, ensure_ascii=False) + ']')
    body = '''\t\t%s
\t\tlocal bbruCampPronouns = [
%s
\t\t];
\t\tforeach (entry in bbruCampPronouns) {
\t\t\tif (entry[1] == null) continue;
\t\t\tlocal gender = entry[1].getGender();
\t\t\tif (typeof gender != "integer" || gender < -1 || gender > 1) continue;
\t\t\tlocal translated = entry[2][gender + 1];
\t\t\tlocal found = false;
\t\t\tforeach (pair in _vars) {
\t\t\t\tif (typeof pair == "array" && pair.len() == 2 && pair[0] == entry[0]) {
\t\t\t\t\tpair[1] = translated;
\t\t\t\t\tfound = true;
\t\t\t\t}
\t\t\t}
\t\t\tif (!found) _vars.push([entry[0], translated]);
\t\t}
''' % (MARKER, ',\n'.join(entries))
    return body.replace('\n', newline)


def inject_pronouns(source, rows):
    if not rows:
        return source, ''
    require(MARKER not in source, 'Pronoun extension already installed')
    # Remove lexemes before counting braces, keeping positions and newlines.
    masked = TOKEN.sub(lambda match: ''.join('\n' if c == '\n' else ' ' for c in match.group()), source)
    methods = list(re.finditer(r'function\s+onPrepareVariables\s*\(\s*_vars\s*\)\s*\{', masked))
    require(len(methods) == 1, 'Expected one onPrepareVariables method')
    depth, closing = 1, None
    for position in range(methods[0].end(), len(masked)):
        if masked[position] == '{':
            depth += 1
        elif masked[position] == '}':
            depth -= 1
            if depth == 0:
                closing = position
                break
    require(closing is not None, 'Unclosed onPrepareVariables method')
    line_start = source.rfind('\n', 0, closing) + 1
    require(not source[line_start:closing].strip(), 'Unexpected inline method ending')
    for row in rows:
        require(re.search(r'\b' + re.escape(row['actor_field']) + r'\s*=\s*null\b', masked) is not None,
                'Actor does not belong to this event: ' + row['actor_field'])
    fragment = pronoun_fragment(rows, '\r\n' if '\r\n' in source else '\n')
    return source[:line_start] + fragment + source[line_start:], fragment


def translate_member(raw, record, version):
    path = record['path']
    pin = record['source'][version]
    require(len(raw) == pin['bytes'] and digest(raw) == pin['sha256'], 'Source member changed: ' + path)
    source = raw.decode('utf-8')
    tokens = string_tokens(source)
    changes, seen, original_values = [], set(), []
    for row in record['translations']:
        index = row['token_index']
        require(type(index) is int and 0 <= index < len(tokens) and index not in seen, 'Invalid/repeated token: ' + path)
        seen.add(index)
        token = tokens[index]
        require(digest(token['value'].encode()) == row['source_value_sha256'][version]
                and token['line'] == row['source_line'][version], 'Source literal changed: ' + path)
        removed = row.get('removed_pronouns', {}).get(version, [])
        validate_text(token['value'], row['russian'], removed, path + ':' + str(token['line']))
        changes.append((token['start'], token['end'], json.dumps(row['russian'], ensure_ascii=False)))
        original_values.append(token['value'])
    translated = source
    for start, end, value in reversed(sorted(changes)):
        translated = translated[:start] + value + translated[end:]
    require(code_skeleton(source) == code_skeleton(translated), 'Executable code changed by literal replacement: ' + path)
    require(len(string_tokens(translated)) == len(tokens), 'String token count changed: ' + path)
    actual_pronouns = {key for row in record['translations'] for key in PRONOUN.findall(row['russian'])}
    require(actual_pronouns == {row['key'] for row in record['pronouns']}, 'Unbound translated pronoun: ' + path)
    result, fragment = inject_pronouns(translated, record['pronouns'])
    require(not fragment or result.count(fragment) == 1, 'Ambiguous pronoun insertion: ' + path)
    recovered = result.replace(fragment, '', 1) if fragment else result
    require(code_skeleton(recovered) == code_skeleton(source), 'Unexpected code delta: ' + path)
    output = result.encode('utf-8')
    return output, {'path': path, 'before_sha256': digest(raw), 'after_sha256': digest(output),
                    'before_bytes': len(raw), 'after_bytes': len(output),
                    'translated_literals': len(changes), 'pronoun_keys': len(record['pronouns']),
                    'executable_code_preserved_except_local_display_variables': True}, original_values


def pinned_zip(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, 'Unexpected archive: ' + path.name)
    archive = ZipFile(BytesIO(raw))
    names = archive.namelist()
    require(len(names) == len(set(names)) and archive.testzip() is None, 'Duplicate member or bad ZIP CRC')
    require(all(not name.startswith(('/', '\\')) and '..' not in Path(name).parts for name in names), 'Unsafe ZIP member')
    return archive


def build(version, core_path, companion_path, output_dir, data_path=HERE / 'translations.json'):
    data = json.loads(data_path.read_text(encoding='utf-8'))
    require(data['schema'] == 'bbru-legends-camp-events-v1' and version in data['versions'], 'Unsupported dataset/version')
    require(not output_dir.exists(), 'Output already exists; choose a fresh directory')
    pins = data['versions'][version]
    with pinned_zip(core_path, pins['core_sha256']) as core, pinned_zip(companion_path, pins['companion_sha256']) as companion:
        records = data['records']
        require(len({record['path'] for record in records}) == len(records), 'Repeated resource')
        changed, checks, source_values = {}, [], []
        for record in records:
            path = record['path']
            require(path not in companion.namelist(), 'Companion already overrides this resource: ' + path)
            body, check, values = translate_member(core.read(path), record, version)
            changed[path] = body
            checks.append(check)
            source_values.extend(values)
        result = BytesIO()
        with ZipFile(result, 'w') as archive:
            archive.comment = core.comment
            for entry in core.infolist():
                archive.writestr(copy(entry), changed.get(entry.filename, core.read(entry)))
        content = result.getvalue()
        with ZipFile(BytesIO(content)) as verified:
            require(verified.namelist() == core.namelist() and verified.testzip() is None, 'Output member list/CRC mismatch')
            for name in verified.namelist():
                expected = changed[name] if name in changed else core.read(name)
                require(verified.read(name) == expected, 'Output readback mismatch: ' + name)
        report = {'schema': 'bbru-legends-camp-events-build-v1', 'status': 'SOURCE_BUILD_VERIFIED',
                  'batch': data['batch'], 'legends_version': version,
                  'input_core_sha256': pins['core_sha256'], 'input_companion_sha256': pins['companion_sha256'],
                  'dataset_sha256': digest(data_path.read_bytes()), 'builder_sha256': digest(Path(__file__).read_bytes()),
                  'output_core_sha256': digest(content), 'output_core_bytes': len(content),
                  'changed_members': len(changed), 'unchanged_members': len(core.namelist()) - len(changed),
                  'translated_literal_locations': len(source_values),
                  'distinct_source_literals': len(set(source_values)),
                  'translated_source_expression_lines': len({(r['path'], t['source_line'][version]) for r in records for t in r['translations']}),
                  'pronoun_keys': sum(len(r['pronouns']) for r in records),
                  'companion_changed': False, 'native_game_started': False, 'installed': False,
                  'gameplay_branches_and_values_changed': False,
                  'squirrel_compilation': 'pending pinned offline compiler', 'members': checks}
    output_dir.mkdir(parents=True, exist_ok=False)
    filename = 'mod_legends-' + version + '-bbru-camp-events-r1.zip'
    (output_dir / filename).write_bytes(content)
    # These are private compile inputs, not files to commit to the public source repository.
    for path, body in changed.items():
        target = output_dir / 'compile-inputs' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    (output_dir / 'build-receipt.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    require(digest((output_dir / filename).read_bytes()) == report['output_core_sha256'], 'Written archive hash mismatch')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', choices=['20.0.4', '20.0.5'], required=True)
    parser.add_argument('--core', type=Path, required=True)
    parser.add_argument('--companion', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = build(args.version, args.core, args.companion, args.out)
    print(json.dumps({key: value for key, value in report.items() if key != 'members'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
