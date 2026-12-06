#!/usr/bin/env python3
"""Deliver the pinned Legends028 repair-description fix after verified Legends027."""
import argparse
import copy
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import runpy
import signal
import stat
import subprocess

# The baseline is installed Legends027 plus the applied one-field ready repair.
SPEC_SHA256 = '873307616148d28112de3c0d1acf24c8bdb9f42515026a662db69f0999bac590'
OWNER = 'bbru-legends028-repair-const-20261206'
PROFILE = 'legends025'
OLD_TARGET = 'mod_bbru_legends_ru-19.4.23-0.1.26.zip'
NEW_TARGET = 'mod_bbru_legends_ru-19.4.23-0.1.27.zip'


def sha(body):
    return hashlib.sha256(body).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def plain_path(path, kind, description):
    require(not path.is_symlink() and path.resolve() == path,
            f'{description}: symlink or path indirection')
    require(path.is_dir() if kind == 'directory' else path.is_file(),
            f'Missing {description}')
    return path


def inventory(directory):
    plain_path(directory, 'directory', 'inventory directory')
    result = {}
    for path in directory.iterdir():
        plain_path(path, 'file', 'inventory file')
        body = path.read_bytes()
        result[path.name] = {'sha256': sha(body), 'bytes': len(body)}
    return result


@contextmanager
def termination_handler(recovering=False):
    def interrupted(number, _frame):
        raise InterruptedError(f'Update interrupted by signal {number}')
    previous = {}
    try:
        for number in (signal.SIGTERM, signal.SIGHUP):
            previous[number] = signal.signal(number, signal.SIG_IGN if recovering else interrupted)
        yield
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


def run_update(player, update_root, spec, api, shortcut):
    plain_path(player, 'directory', 'player root')
    plain_path(update_root, 'directory', 'update root')
    require(update_root == player / 'updates/486-legends028', 'Unexpected update location')
    owner_path = plain_path(update_root / 'owner', 'file', 'owner')
    require(owner_path.read_text().strip() == OWNER == spec['owner'], 'Update owner mismatch')
    require(spec['schema'] == 1 and spec['round'] == 486 and spec['profile_id'] == PROFILE
            and spec['candidate'] == 'Legends028' and spec['old_candidate'] == 'Legends027'
            and spec['module_version'] == '0.1.27', 'Unexpected version or profile')
    require(set(spec['profile_metadata']) == {'label', 'details', 'menu_lines', 'window_title'},
            'Unexpected metadata scope')
    item = spec['payload']
    old_name, new_name, alias = item['old_target'], item['target'], item['file']
    require(old_name == OLD_TARGET and new_name == NEW_TARGET, 'Unexpected archive rename')
    require(Path(alias).name == alias and alias not in (old_name, new_name, '.', '..'),
            'Unsafe payload alias or shared-input overwrite')
    before, after = spec['expected_before'], spec['expected_after']
    require(len(before) == len(after) == 11, 'Expected exactly 11 archives')
    require(set(before) - set(after) == {old_name} and set(after) - set(before) == {new_name}
            and all(before[name] == after[name] for name in set(before) & set(after)),
            'Only one archive rename is permitted')
    require(before[old_name] == item['before_sha256'] and after[new_name] == item['sha256'],
            'Payload pins disagree')
    payload_root = plain_path(update_root / 'payloads', 'directory', 'payload directory')
    payload_path = plain_path(payload_root / alias, 'file', 'payload')
    payload = payload_path.read_bytes()
    require(len(payload) == item['bytes'] and sha(payload) == item['sha256'], 'Changed payload')
    predecessor = spec['predecessor']
    require(predecessor['receipt'] == 'updates/484-legends027/delivery.json'
            and predecessor['round'] == 484 and predecessor['candidate'] == 'Legends027'
            and predecessor['profile_id'] == PROFILE
            and predecessor['ready_repair_receipt'] == 'updates/484-legends027/metadata-fix/applied/receipt.json',
            'Unexpected predecessor')

    config_path = player / 'profiles.json'
    home = player / PROFILE
    ready_path = home / 'ready.json'
    backup = update_root / 'backup-legends025'
    receipt_path = update_root / 'delivery.json'
    alias_path = player / 'inputs' / alias
    predecessor_path = player / predecessor['receipt']
    repair_path = player / predecessor['ready_repair_receipt']
    require(api['ACTIVE_LOCK'] is not None, 'Shared game lock is unavailable')
    with api['lock'](api['ACTIVE_LOCK']), api['lock'](player / '.installation.lock'):
        require(not api['current_games'](), 'Another game is running')
        plain_path(config_path, 'file', 'profile configuration')
        old_config_bytes = config_path.read_bytes()
        require(sha(old_config_bytes) == spec['expected_config_sha256'],
                'Profile configuration changed; exact post484 configuration is required')
        for name in ('backup-legends025', 'delivery.json', 'reverted-delivery.json', 'failed-update.json'):
            path = update_root / name
            require(not path.exists() and not path.is_symlink(),
                    'This update already has evidence; inspect it before proceeding')
        old_config = json.loads(old_config_bytes)
        old_profile = old_config['profiles'][PROFILE]
        require(old_profile['after'] == before, 'Installed profile pins changed')
        require(not old_profile.get('compat_overlay'), 'An independent compatibility prefix is required')
        require(Path(old_profile['donor']).name == old_profile['donor'], 'Unsafe donor path')
        source = player.parent / old_profile['donor']
        for path in (home, home / 'game', home / 'upper', home / 'work', home / 'compatdata',
                     source, source / 'game', player / 'inputs'):
            plain_path(path, 'directory', 'profile directory')
        require(not (home / 'game').is_mount() and not (home / 'compatdata').is_mount(),
                'Profile is already mounted')
        plain_path(ready_path, 'file', 'profile readiness')
        old_ready_bytes = ready_path.read_bytes()
        require(sha(old_ready_bytes) == spec['expected_ready_sha256'], 'Predecessor repaired readiness changed')
        old_ready = json.loads(old_ready_bytes)
        require(old_ready.get('candidate') == 'Legends027' and old_ready.get('module_version') == '0.1.26'
                and old_ready.get('delivery_round') == 484, 'Predecessor readiness version is not repaired 027')
        require(old_ready['donor'] == old_profile['donor'], 'Donor changed')
        plain_path(shortcut, 'file', 'desktop shortcut')
        old_shortcut = shortcut.read_bytes()
        saves = api['isolated_saves'](home / 'compatdata')
        old_saves = inventory(saves)

        # Reject every alias collision before backup creation or a profile mount.
        require(not alias_path.is_symlink() and alias_path.resolve() == alias_path,
                'Input alias is a symlink or path indirection')
        alias_existed = alias_path.exists()
        if alias_existed:
            require(alias_path.is_file() and alias_path.read_bytes() == payload,
                    'Different payload already uses this alias')
        old_inputs = inventory(player / 'inputs')

        # Historical delivery keeps its old nested version; a pinned repair binds the live ready.
        plain_path(predecessor_path, 'file', 'predecessor receipt')
        predecessor_bytes = predecessor_path.read_bytes()
        require(sha(predecessor_bytes) == predecessor['receipt_sha256'], 'Predecessor receipt changed')
        previous = json.loads(predecessor_bytes)
        require(previous.get('schema') == 1 and previous.get('round') == 484
                and previous.get('candidate') == 'Legends027' and previous.get('module_version') == '0.1.26'
                and previous.get('stable_storage_id') == PROFILE
                and previous.get('profile_configuration_sha256') == sha(old_config_bytes)
                and previous.get('installed_sha256') == predecessor['installed_sha256']
                and previous.get('launcher_profile_verification') is True
                and previous.get('rollback_restored_exact_metadata') is True
                and previous.get('qa_instrumentation_included') is False
                and previous.get('archive_count') == 11 and previous.get('changed_archives') == 1,
                'Predecessor delivery does not prove completed Legends484 installation')
        require(predecessor['installed_sha256'] == {old_name: before[old_name]},
                'Predecessor payload pins disagree with configuration')
        plain_path(repair_path, 'file', 'predecessor ready repair receipt')
        repair_bytes = repair_path.read_bytes()
        require(sha(repair_bytes) == predecessor['ready_repair_receipt_sha256'], 'Ready repair receipt changed')
        repair = json.loads(repair_bytes)
        require(repair.get('schema') == 1 and repair.get('status') == 'applied'
                and repair.get('repair_id') == 'bbru-legends027-ready-version-20261206'
                and repair.get('profile_id') == PROFILE and repair.get('changed_fields') == ['module_version']
                and repair.get('before') == '0.1.25' and repair.get('after') == '0.1.26'
                and repair.get('ready_after_sha256') == sha(old_ready_bytes)
                and repair.get('profile_configuration_sha256') == sha(old_config_bytes)
                and repair.get('historical_delivery_sha256') == sha(predecessor_bytes)
                and repair.get('payload_sha256') == before[old_name]
                and repair.get('historical_delivery_unchanged') is True
                and repair.get('payloads_unchanged') is True
                and repair.get('launcher_verification_before_and_after') is True,
                'Predecessor metadata repair is not verified')
        require(old_ready == dict(previous['ready'], module_version='0.1.26'),
                'Historical ready differs beyond the applied version repair')
        verified_before = api['verify_profile'](PROFILE, old_profile, old_config['game_exe_sha256'])
        require(verified_before == old_ready, 'Predecessor Legends readiness changed')

        new_profile = copy.deepcopy(old_profile)
        new_profile.update(copy.deepcopy(spec['profile_metadata']))
        new_profile['after'] = copy.deepcopy(after)
        indices = [index for index, archive in enumerate(new_profile['archives'])
                   if archive.get('target', archive['file']) == old_name]
        require(len(indices) == 1, 'Expected one existing overlay archive reference')
        new_profile['archives'][indices[0]] = {'file': alias, 'target': new_name, 'sha256': item['sha256']}
        new_config = copy.deepcopy(old_config)
        new_config['profiles'][PROFILE] = new_profile
        new_config_bytes = json_bytes(new_config)
        status_name = api['STATUS_ARCHIVE']
        with api['mounted_tree'](home, source / 'game') as game:
            data = game / 'data'
            api['check_archives'](data, before | {status_name: old_ready['status_sha256']})
            plain_path(game / api['GAME_EXE'], 'file', 'game executable')
            api['pinned'](game / api['GAME_EXE'], old_config['game_exe_sha256'])
            original = (data / old_name).read_bytes()
            original_status = (data / status_name).read_bytes()
            modes = {old_name: stat.S_IMODE((data / old_name).stat().st_mode),
                     status_name: stat.S_IMODE((data / status_name).stat().st_mode),
                     'profiles.json': stat.S_IMODE(config_path.stat().st_mode),
                     'ready.json': stat.S_IMODE(ready_path.stat().st_mode)}

        runtime_touched = False
        created_alias = False
        receipt_bytes = None

        def restore_in_game(game):
            data = game / 'data'
            new_path = data / new_name
            if new_path.exists() or new_path.is_symlink():
                plain_path(new_path, 'file', 'new archive during recovery')
                require(new_path.read_bytes() == payload, 'Unexpected new archive during recovery')
                new_path.unlink()
            api['atomic_write'](data / old_name, original, modes[old_name])
            api['atomic_write'](data / status_name, original_status, modes[status_name])
            api['atomic_write'](ready_path, old_ready_bytes, modes['ready.json'])
            api['atomic_write'](config_path, old_config_bytes, modes['profiles.json'])
            api['check_archives'](data, before | {status_name: old_ready['status_sha256']})

        def restore():
            game = home / 'game'
            if game.is_mount():
                # Recover the owned mount even when its first unmount failed.
                restore_in_game(game)
                subprocess.run(['fusermount3', '-u', str(game)], check=True, timeout=15)
            else:
                with api['mounted_tree'](home, source / 'game') as game:
                    restore_in_game(game)
            require(config_path.read_bytes() == old_config_bytes and ready_path.read_bytes() == old_ready_bytes,
                    'Rollback metadata did not match exactly')

        def apply():
            nonlocal runtime_touched
            with api['mounted_tree'](home, source / 'game') as game:
                data = game / 'data'
                api['check_archives'](data, before | {status_name: old_ready['status_sha256']})
                runtime_touched = True
                (data / old_name).unlink()
                api['atomic_write'](data / new_name, payload, modes[old_name])
                (data / status_name).unlink()
                status_sha = api['menu_status'](data, new_profile)
                api['check_archives'](data, after | {status_name: status_sha})
                ready = dict(old_ready, status_sha256=status_sha, candidate='Legends028', delivery_round=486,
                             module_version=spec['module_version'])
                api['atomic_write'](ready_path, json_bytes(ready), modes['ready.json'])
                api['atomic_write'](config_path, new_config_bytes, modes['profiles.json'])
                return ready

        def preserved(expected_inputs):
            require(inventory(saves) == old_saves, 'Save inventory changed')
            plain_path(shortcut, 'file', 'desktop shortcut')
            require(shortcut.read_bytes() == old_shortcut, 'Desktop shortcut changed')
            require(inventory(player / 'inputs') == expected_inputs, 'Existing input inventory changed')
            require(predecessor_path.read_bytes() == predecessor_bytes, 'Predecessor receipt changed')
            require(repair_path.read_bytes() == repair_bytes, 'Predecessor ready repair receipt changed')

        with termination_handler():
            try:
                backup.mkdir()
                for name, body in {old_name: original, status_name: original_status,
                                   'profiles.json': old_config_bytes, 'ready.json': old_ready_bytes,
                                   'save-inventory.json': json_bytes(old_saves),
                                   'input-inventory.json': json_bytes(old_inputs)}.items():
                    api['atomic_write'](backup / name, body)
                if not alias_existed:
                    # Mark ownership before atomic_write: an error can follow its replace.
                    created_alias = True
                    api['atomic_write'](alias_path, payload)
                apply()
                restore()
                ready = apply()
                verified = api['verify_profile'](PROFILE, new_profile, old_config['game_exe_sha256'])
                require(verified == ready, 'Final launcher readiness differs')
                preserved(old_inputs | {alias: {'sha256': item['sha256'], 'bytes': len(payload)}})
                require(config_path.read_bytes() == new_config_bytes, 'Final configuration changed')
                require(all(new_config['profiles'][key] == value for key, value in old_config['profiles'].items()
                            if key != PROFILE), 'Another profile changed')
                receipt = {
                    'schema': 1, 'round': 486, 'candidate': 'Legends028', 'module_version': '0.1.27',
                    'stable_storage_id': PROFILE,
                    'cycle': ['Legends027', 'Legends028', 'Legends027', 'Legends028'],
                    'rollback_restored_exact_metadata': True, 'archive_count': 11,
                    'changed_archives': 1, 'unchanged_archives': 10,
                    'renamed_archive': {'before': old_name, 'after': new_name},
                    'installed_sha256': {new_name: sha(payload)},
                    'predecessor_receipt_sha256': sha(predecessor_bytes),
                    'predecessor_ready_repair_receipt_sha256': sha(repair_bytes),
                    'predecessor_configuration_sha256': sha(old_config_bytes),
                    'profile_configuration_sha256': sha(new_config_bytes), 'ready': ready,
                    'save_inventory_unchanged': True, 'save_count': len(old_saves),
                    'desktop_shortcut_unchanged': True, 'old_inputs_unchanged': True,
                    'other_profiles_unchanged': True, 'launcher_profile_verification': True,
                    'fixed_defect': 'repairDescription root Const lookup',
                    'preserved_headers': 4, 'existing_group_coverage': '51/51 unchanged',
                    'qa_instrumentation_included': False, 'native_verified': False}
                receipt_bytes = json_bytes(receipt)
                api['atomic_write'](receipt_path, receipt_bytes)
                return receipt
            except BaseException as error:
                recovery = {'schema': 1, 'round': 486, 'error': str(error), 'rolled_back': False}
                with termination_handler(recovering=True):
                    # A receipt-cleanup error must never prevent restoration of the profile.
                    cleanup_error = None
                    try:
                        if receipt_path.exists() or receipt_path.is_symlink():
                            plain_path(receipt_path, 'file', 'owned delivery receipt during recovery')
                            require(receipt_bytes is not None and receipt_path.read_bytes() == receipt_bytes,
                                    'Delivery receipt changed during recovery')
                            try:
                                receipt_path.replace(update_root / 'reverted-delivery.json')
                            except OSError as quarantine_error:
                                recovery['delivery_receipt_quarantine_error'] = str(quarantine_error)
                                receipt_path.unlink()
                                recovery['delivery_receipt_removed'] = True
                    except BaseException as receipt_error:
                        cleanup_error = receipt_error
                        recovery['delivery_receipt_cleanup_error'] = str(receipt_error)
                    try:
                        if runtime_touched:
                            restore()
                        if created_alias and (alias_path.exists() or alias_path.is_symlink()):
                            plain_path(alias_path, 'file', 'owned alias during recovery')
                            require(alias_path.read_bytes() == payload, 'Owned input alias changed during recovery')
                            alias_path.unlink()
                        preserved(old_inputs)
                        require(config_path.read_bytes() == old_config_bytes and ready_path.read_bytes() == old_ready_bytes,
                                'Rollback metadata did not match exactly')
                        recovery['rolled_back'] = True
                    except BaseException as restore_error:
                        recovery['recovery_error'] = str(restore_error)
                        raise RuntimeError('Update failed and rollback requires inspection') from restore_error
                    finally:
                        api['atomic_write'](update_root / 'failed-update.json', json_bytes(recovery))
                    if cleanup_error is not None:
                        raise RuntimeError('Profile rolled back, but delivery receipt cleanup requires inspection') from cleanup_error
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--player-root', type=Path,
                        default=Path.home() / '.local/share/battlebrothers-reforged-ru/deck-player-480')
    args = parser.parse_args()
    player = args.player_root
    update_root = player / 'updates/486-legends028'
    spec_path = plain_path(update_root / 'delivery-inputs.json', 'file', 'pinned specification')
    raw = spec_path.read_bytes()
    require(sha(raw) == SPEC_SHA256, 'Specification changed or release is not frozen')
    spec = json.loads(raw)
    launcher = plain_path(player / 'deck-player.py', 'file', 'launcher')
    require(sha(launcher.read_bytes()) == spec['launcher_sha256'], 'Launcher changed')
    api = runpy.run_path(str(launcher), run_name='round486_player')
    shortcut = Path.home() / 'Desktop/Battle Brothers Reforged RU.desktop'
    print(json.dumps(run_update(player, update_root, spec, api, shortcut), ensure_ascii=False))


if __name__ == '__main__':
    main()
