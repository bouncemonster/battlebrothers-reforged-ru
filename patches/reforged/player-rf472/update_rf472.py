#!/usr/bin/env python3
"""Install the exact prepared RF472 archives in the existing RF393 player profile."""
import argparse
import copy
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import runpy
import signal

SPEC_SHA256 = '78dfddabb181e3055a689f59fa8cf5831cf843330535fd64dd92281ee09b7624'
OWNER = 'bbru-rf472-player-20261206'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def save_inventory(directory):
    result = {}
    for path in directory.iterdir():
        require(path.is_file() and not path.is_symlink(), 'Unexpected save object')
        result[path.name] = {'sha256': sha(path.read_bytes()), 'bytes': path.stat().st_size}
    return result


@contextmanager
def rollback_on_termination():
    def interrupted(number, _frame):
        raise InterruptedError(f'Update interrupted by signal {number}')
    previous = {}
    try:
        for number in (signal.SIGTERM, signal.SIGHUP):
            previous[number] = signal.signal(number, interrupted)
        yield
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


def run_update(player, update_root, spec, api, shortcut):
    require(player.resolve() == player and update_root.resolve() == update_root, 'Unexpected path indirection')
    require(update_root == player / 'updates/483-rf472', 'Unexpected update location')
    require((update_root / 'owner').read_text().strip() == OWNER == spec['owner'], 'Update owner mismatch')
    require(spec['profile_id'] == 'rf393', 'Unexpected profile')
    require(len(spec['payloads']) == 2, 'Expected exactly two payloads')
    payloads = {}
    for item in spec['payloads']:
        name, alias = item['target'], item['file']
        require(Path(name).name == name and Path(alias).name == alias and name != alias,
                'Unsafe payload name or shared-input overwrite')
        path = update_root / 'payloads' / alias
        require(path.is_file() and not path.is_symlink(), 'Missing payload')
        data = path.read_bytes()
        require(sha(data) == item['sha256'] and len(data) == item['bytes'], 'Changed payload')
        require(name not in payloads, 'Duplicate payload')
        payloads[name] = data
    require(len(spec['expected_before']) == len(spec['expected_after']) == 24, 'Expected 24 archives')
    require(set(spec['expected_before']) == set(spec['expected_after']), 'Archive additions/removals are not allowed')
    changed = {name for name in spec['expected_before']
               if spec['expected_before'][name] != spec['expected_after'][name]}
    require(changed == set(payloads), 'Unexpected change scope')
    for item in spec['payloads']:
        require(spec['expected_before'][item['target']] == item['before_sha256']
                and spec['expected_after'][item['target']] == item['sha256'], 'Payload pins disagree')

    config_path = player / 'profiles.json'
    home = player / 'rf393'
    ready_path = home / 'ready.json'
    backup = update_root / 'backup-rf393'
    receipt_path = update_root / 'delivery.json'
    with api['lock'](api['ACTIVE_LOCK']), api['lock'](player / '.installation.lock'):
        require(not api['current_games'](), 'Another game is running')
        old_config_bytes = config_path.read_bytes()
        require(sha(old_config_bytes) == spec['expected_config_sha256'], 'Profile configuration changed')
        require(not backup.exists() and not receipt_path.exists(), 'This update already has evidence; inspect it before proceeding')
        old_config = json.loads(old_config_bytes)
        old_profile = old_config['profiles']['rf393']
        require(old_profile['after'] == spec['expected_before'], 'Installed profile pins changed')
        require(not old_profile.get('compat_overlay'), 'An independent compatibility prefix is required')
        old_ready_bytes = ready_path.read_bytes()
        old_ready = json.loads(old_ready_bytes)
        require(old_ready['donor'] == old_profile['donor'], 'Donor changed')
        source = player.parent / old_profile['donor']
        saves = api['isolated_saves'](home / 'compatdata')
        old_saves = save_inventory(saves)
        require(shortcut.is_file() and not shortcut.is_symlink(), 'Shortcut changed')
        old_shortcut = shortcut.read_bytes()
        new_profile = copy.deepcopy(old_profile)
        new_profile.update(copy.deepcopy(spec['profile_metadata']))
        new_profile['after'] = copy.deepcopy(spec['expected_after'])
        replacements = {item['target']: item for item in spec['payloads']}
        replaced = set()
        for i, item in enumerate(new_profile['archives']):
            target = item.get('target', item['file'])
            if target in replacements:
                require(target not in replaced, 'Duplicate archive entry')
                new = replacements[target]
                new_profile['archives'][i] = {'file': new['file'], 'target': target, 'sha256': new['sha256']}
                replaced.add(target)
        require(replaced == set(payloads), 'A replacement is absent from the existing profile')
        new_config = copy.deepcopy(old_config)
        new_config['profiles']['rf393'] = new_profile
        new_config_bytes = json_bytes(new_config)

        # Refuse a collision for either alias before the backup or first staged write.
        for item in spec['payloads']:
            path = player / 'inputs' / item['file']
            require(not path.is_symlink(), 'Input alias is a symlink')
            if path.exists():
                require(path.is_file() and path.read_bytes() == payloads[item['target']],
                        'Different payload already uses this alias')

        # All runtime identities and payloads are validated before creating the backup.
        with api['mounted_tree'](home, source / 'game') as game:
            data = game / 'data'
            api['check_archives'](data, old_profile['after'] | {api['STATUS_ARCHIVE']: old_ready['status_sha256']})
            api['pinned'](game / api['GAME_EXE'], old_config['game_exe_sha256'])
            original_payloads = {name: (data / name).read_bytes() for name in payloads}
            original_status = (data / api['STATUS_ARCHIVE']).read_bytes()
        backup.mkdir()
        for name, body in original_payloads.items():
            (backup / name).write_bytes(body)
        (backup / 'profiles.json').write_bytes(old_config_bytes)
        (backup / 'ready.json').write_bytes(old_ready_bytes)
        (backup / api['STATUS_ARCHIVE']).write_bytes(original_status)
        (backup / 'save-inventory.json').write_bytes(json_bytes(old_saves))

        # New aliases are unreferenced until the configuration is committed.
        for item in spec['payloads']:
            path = player / 'inputs' / item['file']
            require(not path.is_symlink(), 'Input alias is a symlink')
            if path.exists():
                require(path.read_bytes() == payloads[item['target']], 'Different payload already uses this alias')
            else:
                api['atomic_write'](path, payloads[item['target']])

        def restore_in_game(game):
            data = game / 'data'
            for name, body in original_payloads.items():
                api['atomic_write'](data / name, body)
            api['atomic_write'](data / api['STATUS_ARCHIVE'], original_status)
            api['atomic_write'](ready_path, old_ready_bytes)
            api['atomic_write'](config_path, old_config_bytes)
            api['check_archives'](data, old_profile['after'] | {api['STATUS_ARCHIVE']: old_ready['status_sha256']})

        def restore():
            game = home / 'game'
            if game.is_mount():
                # The guarded mount can remain after an unmount failure.
                restore_in_game(game)
                import subprocess
                subprocess.run(['fusermount3', '-u', str(game)], check=True, timeout=15)
            else:
                with api['mounted_tree'](home, source / 'game') as game:
                    restore_in_game(game)
            require(config_path.read_bytes() == old_config_bytes and ready_path.read_bytes() == old_ready_bytes,
                    'Rollback metadata did not match exactly')

        def apply():
            with api['mounted_tree'](home, source / 'game') as game:
                data = game / 'data'
                api['check_archives'](data, old_profile['after'] | {api['STATUS_ARCHIVE']: old_ready['status_sha256']})
                for name, body in payloads.items():
                    api['atomic_write'](data / name, body)
                (data / api['STATUS_ARCHIVE']).unlink()
                status_sha = api['menu_status'](data, new_profile)
                api['check_archives'](data, new_profile['after'] | {api['STATUS_ARCHIVE']: status_sha})
                ready = dict(old_ready, status_sha256=status_sha, candidate='RF472', delivery_round=483)
                api['atomic_write'](ready_path, json_bytes(ready))
                api['atomic_write'](config_path, new_config_bytes)
                return ready

        with rollback_on_termination():
            try:
                apply()
                restore()
                ready = apply()
                api['verify_profile']('rf393', new_profile, old_config['game_exe_sha256'])
                require(save_inventory(saves) == old_saves, 'Save inventory changed')
                require(shortcut.read_bytes() == old_shortcut, 'Desktop shortcut changed')
                require(config_path.read_bytes() == new_config_bytes, 'Final configuration changed')
                require(all(new_config['profiles'][key] == value for key, value in old_config['profiles'].items() if key != 'rf393'),
                        'Another profile changed')
                receipt = {'schema': 1, 'round': 483, 'candidate': 'RF472', 'stable_storage_id': 'rf393',
                           'cycle': ['RF393', 'RF472', 'RF393', 'RF472'], 'rollback_restored_exact_metadata': True,
                           'archive_count': 24, 'changed_archives': 2, 'unchanged_archives': 22,
                           'installed_sha256': {name: sha(body) for name, body in payloads.items()},
                           'profile_configuration_sha256': sha(new_config_bytes), 'ready': ready,
                           'save_inventory_unchanged': True, 'save_count': len(old_saves),
                           'desktop_shortcut_unchanged': True, 'other_profiles_unchanged': True,
                           'launcher_profile_verification': True, 'qa_instrumentation_included': False,
                           'native_verified': False}
                api['atomic_write'](receipt_path, json_bytes(receipt))
                return receipt
            except BaseException as error:
                recovery = {'round': 483, 'error': str(error), 'rolled_back': False}
                try:
                    restore()
                    require(save_inventory(saves) == old_saves and shortcut.read_bytes() == old_shortcut,
                            'Preservation check failed during recovery')
                    recovery['rolled_back'] = True
                except BaseException as restore_error:
                    recovery['recovery_error'] = str(restore_error)
                    raise RuntimeError('Update failed and rollback requires inspection') from restore_error
                finally:
                    if receipt_path.is_file():
                        receipt_path.rename(update_root / 'reverted-delivery.json')
                    (update_root / 'failed-update.json').write_bytes(json_bytes(recovery))
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--player-root', type=Path,
                        default=Path.home() / '.local/share/battlebrothers-reforged-ru/deck-player-480')
    args = parser.parse_args()
    player = args.player_root
    update_root = player / 'updates/483-rf472'
    spec_path = update_root / 'inputs.json'
    require(spec_path.is_file() and not spec_path.is_symlink(), 'Missing pinned specification')
    raw = spec_path.read_bytes()
    require(sha(raw) == SPEC_SHA256, 'Specification changed')
    spec = json.loads(raw)
    launcher = player / 'deck-player.py'
    require(launcher.is_file() and not launcher.is_symlink() and sha(launcher.read_bytes()) == spec['launcher_sha256'],
            'Launcher changed')
    api = runpy.run_path(str(launcher), run_name='round483_player')
    shortcut = Path.home() / 'Desktop/Battle Brothers Reforged RU.desktop'
    print(json.dumps(run_update(player, update_root, spec, api, shortcut), ensure_ascii=False))


if __name__ == '__main__':
    main()
