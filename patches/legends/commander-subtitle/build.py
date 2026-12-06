#!/usr/bin/env python3
"""Build the private Legends 026 overlay from the exact local 025 overlay.

This recipe contains no game, upstream mod, font, or save bytes. It never writes
to an installed game. The input archive must already be available locally.
"""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
from zipfile import ZIP_STORED, ZipFile, ZipInfo


BASE_SHA256 = "0aad9a7aa2a2fea88a42714999b75ce542930ed2d05d6b17d84cf50677111449"
OUTPUT_NAME = "mod_bbru_legends_ru-19.4.23-0.1.25.zip"
LABELS = "ui/mods/bbru/legends_ru_camp_labels.js"
PRELOAD = "scripts/!mods_preload/zzz_bbru_legends_ru.nut"
INPUT_PINS = {
    LABELS: "4d80eed9d67aaf289e4ab0f046b13c9cbcd62d35913dcd995937a3087394bb17",
    PRELOAD: "1040d0434dceb22041c058ea18796c2d72248e5e96f1837cb4e518018426a606",
}
OLD_TEXT = "Выберите палатку и назначьте работников из списка. Самые подходящие указаны первыми."
NEW_TEXT = "Выберите палатку и назначьте работников. Лучшие — в начале списка."


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def changed_member(name, data):
    if name not in INPUT_PINS:
        return data
    require(sha(data) == INPUT_PINS[name], f"Unexpected source member: {name}")
    if name == LABELS:
        before, after = OLD_TEXT.encode("utf-8"), NEW_TEXT.encode("utf-8")
    else:
        before, after = b'Version = "0.1.24"', b'Version = "0.1.25"'
    require(data.count(before) == 1, f"Expected one replacement: {name}")
    return data.replace(before, after)


def build(source, destination):
    require(source.is_file() and not source.is_symlink(), "Input must be a regular local file")
    require(not destination.exists() and not destination.is_symlink(), "Output directory already exists")
    input_bytes = source.read_bytes()
    require(sha(input_bytes) == BASE_SHA256, "Input does not match Legends 025 / 0.1.24")
    # Read the already verified bytes, avoiding a second read of a mutable input.
    import io
    entries = []
    with ZipFile(io.BytesIO(input_bytes)) as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        require(len(names) == len(set(names)) == 21, "Unexpected archive inventory")
        require(set(INPUT_PINS).issubset(names), "Required source members are missing")
        for info in infos:
            path = PurePosixPath(info.filename)
            require(not path.is_absolute() and ".." not in path.parts
                    and "\\" not in info.filename and not info.is_dir(), "Unsafe archive member")
            require(not stat.S_ISLNK(info.external_attr >> 16), "Symlinks are not supported")
            before = archive.read(info)
            after = changed_member(info.filename, before)
            entries.append((info.filename, before, after))
    require({name for name, old, new in entries if old != new} == set(INPUT_PINS),
            "The change must affect exactly the subtitle and version members")
    manifest = {
        "schema": 1,
        "candidate": "026",
        "version": "0.1.25",
        "upstream_version": "19.4.23",
        "private": True,
        "base_candidate": "025",
        "base_module_sha256": BASE_SHA256,
        "module": OUTPUT_NAME,
        "recipe_sha256": sha(Path(__file__).read_bytes()),
        "native_verified": False,
        "scope": "One Commander subtitle translation and the overlay version string",
        "members": [{"path": name, "before_sha256": sha(old), "after_sha256": sha(new),
                     "changed": old != new, "bytes": len(new)} for name, old, new in entries],
    }
    # An exclusively created output directory prevents accidental replacement.
    destination.mkdir(parents=False)
    output = destination / OUTPUT_NAME
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, _old, data in entries:
            info = ZipInfo(name, date_time=(2026, 12, 6, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = ZIP_STORED
            archive.writestr(info, data)
    with ZipFile(output) as archive:
        require(archive.testzip() is None, "Output archive CRC check failed")
        require(archive.namelist() == names, "Output inventory changed")
        for name, _old, data in entries:
            require(archive.read(name) == data, f"Output member differs: {name}")
    result = output.read_bytes()
    manifest.update(module_sha256=sha(result), module_bytes=len(result),
                    changed_members=2, unchanged_members=19)
    with (destination / "candidate026.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.input, args.output_dir)
    print(json.dumps({key: result[key] for key in
                      ("candidate", "version", "module", "module_sha256", "module_bytes",
                       "changed_members", "unchanged_members")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
