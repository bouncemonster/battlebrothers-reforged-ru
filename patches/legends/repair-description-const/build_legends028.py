#!/usr/bin/env python3
"""Build private Legends 028 from the exact Legends 027 V2 archive.

Only the author repair-description root lookup and the preload version change.
This recipe contains no game, upstream mod, font, save, or runtime binary bytes.
It uses the Python standard library and does not install or publish anything.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo

BASE_NAME = "mod_bbru_legends_ru-19.4.23-0.1.26.zip"
BASE_SHA256 = "4825d97fd142e32362d7793f0aaf69effbea0baec7e95adacf9f77d730ed0967"
BASE_BYTES = 244945
OUTPUT_NAME = "mod_bbru_legends_ru-19.4.23-0.1.27.zip"
EQUIPMENT = "bbru/legends/equipment_work.nut"
PRELOAD = "scripts/!mods_preload/zzz_bbru_legends_ru.nut"
LABELS = "ui/mods/bbru/legends_ru_camp_labels.js"
V2_LABELS_SHA256 = "c2e80c2fa62f39a2db1d34975ee729732d3928caddebcb3cd19f1012025dfb54"
INPUT_PINS = {
    EQUIPMENT: "e0e23d72a70998a39b4c3596b72cd6d8e6894ef011c08d2f2e25de86398350dd",
    PRELOAD: "8a017d79bd97e07e820179dce86cb027bd889ff27b88855feac3caa34f827a09",
}
OUTPUT_PINS = {
    EQUIPMENT: "84991aa4d77b290b0d691880ed6447d1e87e3d4df4c6857b0325d7ddb8b88a86",
    PRELOAD: "415f7aa18ac06fc8634ec0caf0f503a06c1ec36da2e5fc06cb9e6a1bf73c595b",
}
PATCHES = {
    EQUIPMENT: (b"local color = building.Const.UI.Color.PositiveEventValue;",
                b"local color = ::Const.UI.Color.PositiveEventValue;"),
    PRELOAD: (b'Version = "0.1.26"', b'Version = "0.1.27"'),
}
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
    if name not in PATCHES:
        return data
    require(sha(data) == INPUT_PINS[name], f"Unexpected source member: {name}")
    before, after = PATCHES[name]
    require(data.count(before) == 1, f"Expected one replacement: {name}")
    data = data.replace(before, after, 1)
    require(sha(data) == OUTPUT_PINS[name], f"Unexpected patched member: {name}")
    return data


def build(source, destination):
    source, destination = Path(source), Path(destination)
    require(source.is_file() and not source.is_symlink(), "Input must be a regular local file")
    require(not destination.exists() and not destination.is_symlink(), "Output directory already exists")
    input_bytes = source.read_bytes()
    require(len(input_bytes) == BASE_BYTES and sha(input_bytes) == BASE_SHA256,
            "Input does not match Legends 027 V2 / 0.1.26")
    entries = []
    with ZipFile(io.BytesIO(input_bytes)) as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        require(len(names) == len(set(names)) == MEMBER_COUNT, "Unexpected archive inventory")
        require(set(INPUT_PINS).union({LABELS}).issubset(names), "Required source members are missing")
        for info in infos:
            validate_member(info)
        require(archive.testzip() is None, "Input archive CRC check failed")
        require(sha(archive.read(LABELS)) == V2_LABELS_SHA256, "The 027 V2 DOM guard is missing")
        for info in infos:
            before = archive.read(info)
            entries.append((info.filename, before, changed_member(info.filename, before)))
    changed = [name for name, old, new in entries if old != new]
    unchanged = [name for name, old, new in entries if old == new]
    require(set(changed) == set(PATCHES) and len(changed) == 2 and len(unchanged) == 19,
            "The change must affect exactly equipment_work and preload version")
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
            require(info.compress_type == ZIP_STORED, f"Unexpected compression: {info.filename}")
        for name, _old, data in entries:
            require(archive.read(name) == data, f"Output member differs: {name}")
        require(sha(archive.read(LABELS)) == V2_LABELS_SHA256, "V2 labels changed")
    result = output.read_bytes()
    manifest = {
        "schema": 1, "round": 486, "candidate": "Legends028", "version": "0.1.27",
        "upstream_version": "19.4.23", "private": True,
        "base_candidate": "Legends027 V2", "base_module": BASE_NAME,
        "base_module_sha256": BASE_SHA256, "base_module_bytes": len(input_bytes),
        "module": OUTPUT_NAME, "module_sha256": sha(result), "module_bytes": len(result),
        "recipe_sha256": sha(Path(__file__).read_bytes()), "native_verified": False,
        "scope": "repairDescription root Const lookup and preload version only",
        "member_count": MEMBER_COUNT, "compression": "ZIP_STORED",
        "changed_members": len(changed), "unchanged_members": len(unchanged),
        "input_crc_verified": True, "output_crc_verified": True,
        "inventory_preserved": True, "inventory_order_preserved": True,
        "v2_dom_guard_preserved": True, "v2_labels_sha256": V2_LABELS_SHA256,
        "members": [{"path": name, "before_sha256": sha(old), "after_sha256": sha(new),
                     "changed": old != new, "before_bytes": len(old), "bytes": len(new)}
                    for name, old, new in entries],
        "delta": {"changed_member_paths": changed, "unchanged_member_paths": unchanged,
                  "root_lookup_replacements": 1, "version_before": "0.1.26", "version_after": "0.1.27"},
    }
    with (destination / "candidate028.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Exact local " + BASE_NAME)
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory; parent must exist")
    args = parser.parse_args()
    try:
        result = build(args.input, args.output_dir)
    except (OSError, ValueError, BadZipFile) as error:
        parser.error(str(error))
    print(json.dumps({key: result[key] for key in
                      ("candidate", "version", "module", "module_sha256", "module_bytes",
                       "recipe_sha256", "changed_members", "unchanged_members", "native_verified")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
