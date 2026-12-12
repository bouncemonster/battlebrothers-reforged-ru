"""Private-input recipe for the Legends 20.0.5 Russian tooltip overlay.

This module reads pinned archives in memory. It never writes to the game,
touches a player profile, extracts members to disk, or starts a process.
"""
from argparse import ArgumentParser
from copy import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
CORE = '953160029e34c3947057d580f8275c21e90207dcdea1ae33422d809977b7b37e'
PARENT = '52fc05c3916b39cb1bc2ffb528a221b5afceaa768cff11bbd626e32d385d89f3'
OUTPUT = '724a4b1d6d2450ebae9ed19205f7dba73f664b16bf61e6883cf3e010416d0bf9'
MEMBER = 'bbru/legends20/settlement_names.nut'
BASE = 'e059d58b8de87de21b92054f051ffecdf632530c3448bff297192c4271daecbe'
TRANSLATIONS = '2014f32d353998cee5e280b7e0a4027732f96540e1ab3defe1634b9147fd90a1'
TEMPLATE = '568706691e7780e7da0bf8eaabf112b425091854b0eb09ede1921a8a7fbf02ac'
VM_MODULE = 'e5fbec7b74ba9ec78116dddd6d0e1c6ce54175332b88b68ac722b4bdd32b75d7'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(raw, digest, what):
    require(sha256(raw).hexdigest() == digest, 'Unrecognized ' + what)
    return raw


def local_text(name, digest):
    text = (HERE / name).read_text(encoding='utf-8')
    pinned(text.encode(), digest, name)
    return text


def translations():
    return json.loads(local_text('ru.json', TRANSLATIONS))


def template():
    # Restore the separator before the following game script block.
    return local_text('projection.nut.in', TEMPLATE) + '\n\n'


def base_rows(rows):
    canonical = json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode()
    pinned(canonical, BASE, 'base UI labels')
    return rows


def labels_from_functions(tooltip, strings):
    """Make private labels from local reader records of two pinned base functions.

    A record has lists of literals (value) and instructions (op, arg1).
    The relation table repeats its central value. Preserve first occurrence order.
    """
    raw = [tooltip['literals'][n]['value'] for n in (11, 12, 22, 43)]
    ops = strings['instructions'][731:741]
    require(len(ops) == 10 and all(op['op'] == 'APPENDARRAY' for op in ops), 'Relation table drift')
    states = [strings['literals'][op['arg1']]['value'] for op in ops]
    return base_rows([raw, list(dict.fromkeys(states))])


def pairs(keys, values):
    require(len(keys) == len(set(keys)) == len(values), 'Row count or identity mismatch')
    return dict(zip(keys, values, strict=True))


def sq(value):
    if isinstance(value, dict):
        return '{\n' + ',\n'.join('[' + sq(k) + ']=' + sq(v) for k, v in value.items()) + '\n}'
    if isinstance(value, list):
        return '[' + ','.join(map(sq, value)) + ']'
    return json.dumps(value, ensure_ascii=False)


def dictionary(core, labels):
    """The source strings and icon identifiers stay in the local input archives."""
    base, states = base_rows(labels)
    ru = translations()
    descriptions, situations = [], []

    def source(name):
        return core.read(name).decode('utf-8')

    for name in sorted(core.namelist()):
        if re.fullmatch('scripts/entity/world/settlements/legends_[^/]+.nut', name):
            code = source(name)
            if 'function getDescription()' in code:
                section = code.split('function getDescription()')[1].split('function getUIDescription')[0]
                entries = re.findall(r'return "([^"]+)"', section)
                require(len(entries) == 3, 'Settlement description count changed')
                descriptions.extend(entries)
        elif name.startswith('scripts/entity/world/settlements/situations/') and name.endswith('.nut'):
            if name.endswith('/legend_degrading_effort_situation.nut'):
                continue
            code = source(name)
            situations.append((re.search(r'this\.m\.Name = "([^"]+)"', code)[1],
                               re.search(r'this\.m\.Icon = "([^"]+)"', code)[1]))

    flavor = source('mod_legends/config/z_mod_factions.nut')
    traits = re.findall(r'Name = "(.*?)",\s+Color = ::Const.UI.Color.(\w+)', flavor)
    houses = source('mod_legends/hooks/config/faction_traits_archetypes.nut')
    motto_groups = re.findall(r'Mottos = \[(.*?)\]', houses, re.S)
    mottos = list(dict.fromkeys(t for g in motto_groups for t in re.findall(r'"([^"]+)"', g)))
    hook = source('mod_legends/hooks/entity/world/settlement.nut')
    tooltip = hook.split('o.getTooltip = function ()')[1].split('return ret;\n\t}')[0]
    literals = re.findall(r'text\s*=\s*"([^"]+)"', tooltip)
    require(len(literals) == 8, 'Tooltip layout changed')
    desc = pairs(descriptions, ru['descriptions'])
    desc.update(pairs(base[:2], ru['base'][:2]))
    values = dict(
        description=desc,
        relations=pairs([base[3] + state for state in states],
                        [ru['base'][3] + state for state in ru['relations']]),
        traits=pairs([name for name, _ in traits],
                     [[value, color] for (_, color), value in zip(traits, ru['traits'], strict=True)]),
        mottos=pairs(['[i]"' + text + '"[/i]' for text in mottos],
                     ['[i]«' + text + '»[/i]' for text in ru['mottos']]),
        events=pairs([literals[3] + name for name, _ in situations],
                     ['Событие\n' + value for value in ru['situations']]),
        situations=pairs([name for name, _ in situations],
                         [[value, icon] for (_, icon), value in zip(situations, ru['situations'], strict=True)]))
    fields = dict(VISIT=base[2], UPGRADE=literals[0], BUY=literals[1],
                  SELL=literals[2], TIER=literals[6], WEALTH=literals[7])
    fragment = template()
    for name, value in fields.items():
        key = '@@' + name + '@@'
        require(fragment.count(key) == 1, 'Template token drift')
        fragment = fragment.replace(key, sq(value))
    return 'local td=' + sq(values) + ';\n' + fragment


def render(parent, insertion):
    before = parent.read(MEMBER).decode('utf-8')
    at = 'local function projectTooltip(o, result)'
    end = '++report.TooltipTitlesProjected;\n    return translated;'
    require(before.count(at) == before.count(end) == 1, 'Projection anchors changed')
    script = before.replace(at, insertion + at).replace(end, end.replace('return translated;', 'return tdRows(translated);'))
    return pinned(script.encode(), VM_MODULE, 'rendered projection')


def build(core_bytes, parent_bytes, labels):
    pinned(core_bytes, CORE, '20.0.5 localized core')
    pinned(parent_bytes, PARENT, 'R7 companion')
    result = BytesIO()
    with ZipFile(BytesIO(core_bytes)) as core, ZipFile(BytesIO(parent_bytes)) as parent:
        replacement = render(parent, dictionary(core, labels))
        with ZipFile(result, 'w') as archive:
            archive.comment = parent.comment
            for record in parent.infolist():
                entry = copy(record)
                archive.writestr(entry, replacement if record.filename == MEMBER else parent.read(record))
                entry.external_attr = record.external_attr
        with ZipFile(result) as checked:
            require(checked.namelist() == parent.namelist() and checked.testzip() is None, 'Inventory or CRC changed')
            changed = [n for n in parent.namelist() if checked.read(n) != parent.read(n)]
            require(changed == [MEMBER], 'Unrelated member changed')
    return pinned(result.getvalue(), OUTPUT, 'output archive or compression environment')


def save(path, data):
    with path.open('xb') as handle:
        handle.write(data)


def main():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('core', 'companion', 'labels', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    payload = build(args.core.read_bytes(), args.companion.read_bytes(),
                    json.loads(args.labels.read_text(encoding='utf-8')))
    save(args.out, payload)
    print(json.dumps(dict(output_sha256=OUTPUT, bytes=len(payload), installed=False, native_acceptance=False)))


if __name__ == '__main__':
    main()
