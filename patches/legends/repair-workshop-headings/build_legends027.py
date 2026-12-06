#!/usr/bin/env python3
"""Build the private Legends 027 overlay from the exact local 026 overlay.

This standalone recipe contains only author-owned patch snippets and metadata;
it contains no game, upstream mod, font, or save bytes. The base archive must
already be available locally. The recipe creates a new output directory and
performs no installation, download, upload, or native game execution.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo


BASE_NAME = "mod_bbru_legends_ru-19.4.23-0.1.25.zip"
BASE_SHA256 = "ad0c75c0dd6dcfee439f05858f7386cd55c879d995f326267baeac3b27ee5188"
OUTPUT_NAME = "mod_bbru_legends_ru-19.4.23-0.1.26.zip"
LABELS = "ui/mods/bbru/legends_ru_camp_labels.js"
PRELOAD = "scripts/!mods_preload/zzz_bbru_legends_ru.nut"
INPUT_PINS = {
    LABELS: "4488c29bdb222ea8cffc7d7d21233ae5ec615886a755e30fe9d5e2ea3d431a5c",
    PRELOAD: "81a44a6d716e213d0ce633dba570ecacba5ddac68f27c22c6946e77c6518812d",
}
OUTPUT_PINS = {
    LABELS: "c2e80c2fa62f39a2db1d34975ee729732d3928caddebcb3cd19f1012025dfb54",
    PRELOAD: "8a017d79bd97e07e820179dce86cb027bd889ff27b88855feac3caa34f827a09",
}
HELPER_ANCHOR = "    function translateCampHeader(dialog, data) {\n"
EQUIPMENT_HELPER = """    function translateEquipmentHeaders(dialog, kind, enabled) {
        if (typeof dialog.children !== 'function') return;
        var contents = dialog.children('.content');
        if (!contents || contents.length !== 1 || typeof contents.children !== 'function') return;
        var stash = contents.children('.column.is-left').children('.row.is-header');
        var queue = contents.children('.column.is-right').children('.row.is-header');
        translateWorkLabel(dialog, stash, 'Stash', 'Запас', enabled);
        if (kind === 'Repair') translateWorkLabel(dialog, queue, 'Repairs', 'Ремонт', enabled);
        else translateWorkLabel(dialog, queue, 'Salvage', 'Разбор', enabled);
    }

"""
CALL_ANCHOR = "            if (entry[0] === 'Crafting' || entry[0] === 'Healer') translateWorkLabels(dialog, screen, entry[0], enabled);\n"
EQUIPMENT_CALL = "            if (entry[0] === 'Repair' || entry[0] === 'Workshop') translateEquipmentHeaders(dialog, entry[0], enabled);\n"
LABEL_PATCHES = (
    (HELPER_ANCHOR, EQUIPMENT_HELPER + HELPER_ANCHOR),
    (CALL_ANCHOR, CALL_ANCHOR + EQUIPMENT_CALL),
)
FIXED_TIMESTAMP = (2026, 12, 6, 0, 0, 0)
MEMBER_COUNT = 21


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_member(info):
    name = info.filename
    path = PurePosixPath(name)
    require(bool(name) and bool(path.parts) and info.orig_filename == name and str(path) == name
            and not path.is_absolute() and ".." not in path.parts
            and "\\" not in name and ":" not in name and not info.is_dir(),
            f"Unsafe archive member: {name!r}")
    mode = info.external_attr >> 16
    require(not stat.S_ISLNK(mode) and stat.S_IFMT(mode) in (0, stat.S_IFREG),
            f"Archive member is not a regular file: {name!r}")
    require(not info.flag_bits & 1, f"Encrypted archive member: {name!r}")


def changed_member(name, data):
    if name not in INPUT_PINS:
        return data
    require(sha(data) == INPUT_PINS[name], f"Unexpected source member: {name}")
    if name == LABELS:
        patches = [(old.encode("utf-8"), new.encode("utf-8"))
                   for old, new in LABEL_PATCHES]
    else:
        patches = [(b'Version = "0.1.25"', b'Version = "0.1.26"')]
    for before, after in patches:
        require(data.count(before) == 1, f"Expected one replacement: {name}")
        data = data.replace(before, after, 1)
    require(sha(data) == OUTPUT_PINS[name], f"Unexpected patched member: {name}")
    return data


def build(source, destination):
    source, destination = Path(source), Path(destination)
    require(source.is_file() and not source.is_symlink(),
            "Input must be a regular local file, not a symlink")
    require(not destination.exists() and not destination.is_symlink(),
            "Output directory already exists")
    input_bytes = source.read_bytes()
    require(sha(input_bytes) == BASE_SHA256,
            "Input does not match Legends 026 / 0.1.25")
    # Use the verified bytes, avoiding a second read of a mutable input file.
    entries = []
    with ZipFile(io.BytesIO(input_bytes)) as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        require(len(names) == len(set(names)) == MEMBER_COUNT,
                "Unexpected archive inventory")
        require(set(INPUT_PINS).issubset(names),
                "Required source members are missing")
        for info in infos:
            validate_member(info)
        require(archive.testzip() is None, "Input archive CRC check failed")
        for info in infos:
            before = archive.read(info)
            after = changed_member(info.filename, before)
            entries.append((info.filename, before, after))
    changed = [name for name, old, new in entries if old != new]
    unchanged = [name for name, old, new in entries if old == new]
    require(len(changed) == 2 and set(changed) == set(INPUT_PINS)
            and len(unchanged) == 19,
            "The change must affect exactly the labels and version members")
    manifest = {
        "schema": 1,
        "candidate": "027",
        "version": "0.1.26",
        "upstream_version": "19.4.23",
        "private": True,
        "base_candidate": "026",
        "base_module": BASE_NAME,
        "base_module_sha256": BASE_SHA256,
        "base_module_bytes": len(input_bytes),
        "module": OUTPUT_NAME,
        "recipe_sha256": sha(Path(__file__).read_bytes()),
        "native_verified": False,
        "scope": "Four Repair/Workshop column headers and the overlay version string",
        "member_count": MEMBER_COUNT,
        "compression": "ZIP_STORED",
        "members": [{"path": name, "before_sha256": sha(old),
                     "after_sha256": sha(new), "changed": old != new,
                     "before_bytes": len(old), "bytes": len(new)}
                    for name, old, new in entries],
        "delta": {
            "changed_member_paths": changed,
            "unchanged_member_paths": unchanged,
            "intended_header_occurrences": 4,
            "header_translations": [
                {"dialog": "Repair", "before": ["Stash", "Repairs"],
                 "after": ["Запас", "Ремонт"]},
                {"dialog": "Workshop", "before": ["Stash", "Salvage"],
                 "after": ["Запас", "Разбор"]},
            ],
            "version_before": "0.1.25",
            "version_after": "0.1.26",
        },
    }
    # mkdir and exclusive file creation prevent replacing an existing output.
    destination.mkdir(parents=False)
    output = destination / OUTPUT_NAME
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, _old, data in entries:
            info = ZipInfo(name, date_time=FIXED_TIMESTAMP)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = ZIP_STORED
            archive.writestr(info, data)
    with ZipFile(output) as archive:
        require(archive.testzip() is None, "Output archive CRC check failed")
        require(archive.namelist() == names, "Output inventory or order changed")
        for info in archive.infolist():
            validate_member(info)
            require(info.compress_type == ZIP_STORED,
                    f"Output member is compressed: {info.filename}")
        for name, _old, data in entries:
            require(archive.read(name) == data, f"Output member differs: {name}")
    result = output.read_bytes()
    manifest.update(module_sha256=sha(result), module_bytes=len(result),
                    changed_members=len(changed), unchanged_members=len(unchanged),
                    input_crc_verified=True, output_crc_verified=True,
                    inventory_preserved=True, inventory_order_preserved=True)
    with (destination / "candidate027.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="Local exact " + BASE_NAME)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="New directory whose parent already exists")
    args = parser.parse_args()
    try:
        result = build(args.input, args.output_dir)
    except (OSError, ValueError, BadZipFile) as error:
        parser.error(str(error))
    print(json.dumps({key: result[key] for key in
                      ("candidate", "version", "module", "module_sha256",
                       "module_bytes", "recipe_sha256", "changed_members",
                       "unchanged_members", "native_verified")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
