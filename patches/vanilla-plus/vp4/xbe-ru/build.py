"""Build the private XBE Russian supplement from a reviewed, pinned corpus.

Only the additive loader and generator are public. The reviewed source text
and generated archive stay with the private player package.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import zipfile

PRELOAD = 'scripts/!mods_preload/mod_bbru_xbe_ru.nut'
DATA = 'scripts/bbru/xbe_ru_data.nut'
XBE_SHA256 = '36ab8d2e58e9d513d67457631b2902cf8c138f11f794e27072e3c778eb3c9229'
CAPTURE = re.compile(r'<([A-Za-z_]\w*)(?::([A-Za-z_]\w*))?>')
TYPES = {'str', 'int', 'val', 'tag', 'word', 'line', 'str_tag', 'int_tag', 'val_tag', 'img'}
COLOR_PATTERN_KEYS = {
    'Has [color=<c:str>]-5%[/color] chance to hit',
    'Has [color=<c:str>]+5%[/color] chance to hit',
    'Has [color=<c:str>]+20%[/color] chance to hit',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def literal(value):
    return json.dumps(value, ensure_ascii=False)


def compile_pair(pair):
    # Rosetta 0.5.0 indexes inline color captures under the unusable key
    # "[color=". Complete tag captures keep both tags and the signed number,
    # and are indexed under words actually present in the rendered tooltip.
    if pair['en'] not in COLOR_PATTERN_KEYS:
        return pair
    result = dict(pair)
    result['en'] = pair['en'].replace('[color=<c:str>]', '<open:tag>').replace('[/color]', '<close:tag>')
    result['ru'] = pair['ru'].replace('[color=<c>]', '<open>').replace('[/color]', '<close>')
    return result


def validate(records):
    """Validate text contracts, including repeated source locations."""
    if not isinstance(records, list) or not records:
        raise ValueError('Empty or invalid reviewed corpus')
    pairs, identities = {}, set()
    for row in records:
        identity = row['id']
        if identity in identities:
            raise ValueError('Repeated source identity: '+identity)
        identities.add(identity)
        en, ru = row['english'], row['russian']
        kind = row['kind']
        if kind not in {'literal', 'blank_dictionary', 'dynamic_template'}:
            raise ValueError('Unknown translation kind')
        if (not isinstance(en, str) or not isinstance(ru, str) or not en.strip()
                or not re.search('[А-Яа-яЁё]', ru) or en in {'dirt', 'body'}):
            raise ValueError('Empty, technical or non-Russian translation')
        if any(ord(c) < 32 and c not in '\n\t' for c in en+ru):
            raise ValueError('Unexpected control character')
        variables = r'%[A-Za-z_]\w*%'
        if Counter(re.findall(variables, en)) != Counter(re.findall(variables, ru)):
            raise ValueError('Changed game variables: '+identity)
        if en.count('\n') != ru.count('\n'):
            raise ValueError('Changed paragraph breaks: '+identity)
        ec, rc = CAPTURE.findall(en), CAPTURE.findall(ru)
        if kind == 'dynamic_template':
            names = [name for name, _ in ec]
            if not names or len(set(names)) != len(names) or any(t not in TYPES for _, t in ec):
                raise ValueError('Invalid source capture: '+identity)
            if Counter(names) != Counter(name for name, _ in rc) or any(t and t not in TYPES for _, t in rc):
                raise ValueError('Changed replacement captures: '+identity)
        elif ec or rc:
            raise ValueError('Unexpected captures in literal: '+identity)
        # Compare BBCode and image paths after normalizing capture type annotations.
        normalize = lambda s: CAPTURE.sub(lambda m: '<'+m[1]+'>', s)
        tag_pattern = r'\[[^\]]+\]|gfx/[A-Za-z0-9_/.]+\.png'
        if re.findall(tag_pattern, normalize(en)) != re.findall(tag_pattern, normalize(ru)):
            raise ValueError('Changed display tags: '+identity)
        number_pattern = r'(?<![A-Za-z_])[-+]?\d+(?:\.\d+)?%?'
        if Counter(re.findall(number_pattern, normalize(en))) != Counter(re.findall(number_pattern, normalize(ru))):
            raise ValueError('Changed display numbers: '+identity)
        if Counter(len(group.split('|')) for group in re.findall(r'\{([^{}]*)\}', en)) != Counter(
                len(group.split('|')) for group in re.findall(r'\{([^{}]*)\}', ru)):
            raise ValueError('Changed random text alternatives: '+identity)
        pair = {'en': en, 'ru': ru}
        if kind == 'dynamic_template':
            pair['mode'] = 'pattern'
        if en in pairs and pairs[en] != pair:
            raise ValueError('Conflicting translations for one English key')
        pairs[en] = pair
    return [pairs[key] for key in sorted(pairs)]


def build(corpus, expected_sha, output):
    corpus, output = Path(corpus), Path(output)
    if not re.fullmatch('[a-f0-9]{64}', expected_sha):
        raise ValueError('Invalid reviewed corpus SHA-256')
    raw = corpus.read_bytes()
    if sha(raw) != expected_sha:
        raise ValueError('Reviewed corpus SHA-256 mismatch')
    records = json.loads(raw)
    reviewed_pairs = validate(records)
    pairs = [compile_pair(pair) for pair in reviewed_pairs]
    data = '// Private reviewed XBE display data; no game mechanics.\n::BBRUXbeRU.Pairs = [\n'
    for pair in pairs:
        data += '    {' + ', '.join(key+' = '+literal(value) for key, value in pair.items()) + '},\n'
    data += '];\n'
    preload = Path(__file__).with_name('preload.nut').read_bytes()
    members = {PRELOAD: preload, DATA: data.encode('utf-8')}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for name, body in sorted(members.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    body = stream.getvalue()
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != set(members):
            raise ValueError('Generated archive failed readback')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as target:
        target.write(body)
    if sha(output.read_bytes()) != sha(body):
        raise OSError('Written archive differs')
    return {'schema': 1, 'profile': 'VP4', 'module_version': '1.0.0', 'private': True,
            'sha256': sha(body), 'bytes': len(body), 'reviewed_corpus_sha256': expected_sha,
            'source_records': len(records), 'unique_pairs': len(pairs),
            'literal_pairs': sum('mode' not in p for p in pairs),
            'pattern_pairs': sum('mode' in p for p in pairs),
            'rosetta_color_key_adaptations': sum(p['en'] in COLOR_PATTERN_KEYS for p in reviewed_pairs),
            'supported_xbe_archive_sha256': XBE_SHA256,
            'members': {name: sha(value) for name, value in members.items()},
            'installed': False, 'native_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--corpus-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.corpus, args.corpus_sha256, args.output), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
