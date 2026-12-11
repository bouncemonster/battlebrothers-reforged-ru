#!/usr/bin/env python3
"""Apply the exact reviewed display-only patch to the pinned private RU companion."""

import argparse
from copy import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

SOURCE_SHA256 = "6b30d2d47ca8cc01671fc6d900fabb6a684acf48ebf6c44c7800f83edc601469"
PATCH_SHA256 = "6f403d30403516cc5146a837953caff979e3a27fbf5ab290b256b904b67ff181"
PINS = {
    "ui/mods/bbru/legends20_ui.js": (
        "05e0502e5f8fc05d4427f47e512d9eb7d1cf7e5845bf6670d61d230137072f1b",
        "f75aa7b450c87fd66967e5f365b540d62bd07c90f0698f200e31f2f859ffed15"),
    "ui/mods/bbru/legends20_ui_lifecycle.js": (
        "b71d2e7fd2a8b7852ef97113cb55f6472a908406582fa8545204cfc81225ecdc",
        "0b656f35eb04710640a375eda75ea24d5831dfa0df84f9227bfb1cbd429204a1"),
    "ui/mods/bbru/legends_ru_startup.js": (
        "b6fea9f5002c8c5321fba1c7b5f482924ca1e2fd19b5a7264d9ac99eaf04943f",
        "0ff06b22b5f078f53a0a88f215333dc3839c2d019405de893e60e795429e68b4"),
}
META = ("filename", "date_time", "compress_type", "comment", "extra",
        "create_system", "create_version", "extract_version", "flag_bits",
        "volume", "internal_attr", "external_attr")
HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)\n$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def patched_members(archive, patch):
    """Apply only this hash-pinned unified diff, without offsets or fuzzy context."""
    lines = patch.decode("utf-8").splitlines(keepends=True)
    result, index = {}, 0
    while index < len(lines):
        require(lines[index].startswith("--- a/ru/"), "Unexpected source header")
        member = lines[index][len("--- a/ru/"):].rstrip("\n")
        require(member in PINS and member not in result, "Unexpected or repeated member")
        require(lines[index + 1] == "+++ b/ru/" + member + "\n", "Unexpected target header")
        original = archive.read(member)
        require(sha256(original).hexdigest() == PINS[member][0], "Source member differs")
        source = original.decode("utf-8").splitlines(keepends=True)
        output, cursor = [], 0
        index += 2
        while index < len(lines) and lines[index].startswith("@@ "):
            match = HUNK.fullmatch(lines[index])
            require(match is not None, "Unexpected hunk header")
            old_start, old_count, new_start, new_count = (
                int(match[1]) - 1, int(match[2] or 1),
                int(match[3]) - 1, int(match[4] or 1))
            require(cursor <= old_start <= len(source), "Hunk position differs")
            output.extend(source[cursor:old_start])
            require(len(output) == new_start, "Output hunk position differs")
            cursor, old_seen, new_seen = old_start, 0, 0
            index += 1
            while index < len(lines) and not lines[index].startswith(("@@ ", "--- a/")):
                line = lines[index]
                require(line[:1] in (" ", "-", "+"), "Unexpected patch operation")
                if line[0] in " -":
                    require(cursor < len(source) and source[cursor] == line[1:], "Exact patch context differs")
                    cursor += 1
                    old_seen += 1
                if line[0] in " +":
                    output.append(line[1:])
                    new_seen += 1
                index += 1
            require((old_seen, new_seen) == (old_count, new_count), "Hunk counts differ")
        output.extend(source[cursor:])
        candidate = "".join(output).encode("utf-8")
        require(sha256(candidate).hexdigest() == PINS[member][1], "Candidate member differs")
        result[member] = candidate
    require(result.keys() == PINS.keys(), "Incomplete display patch")
    return result


def build(source, destination):
    original = source.read_bytes()
    patch = Path(__file__).with_name("ui-compact-msu.patch").read_bytes()
    require(sha256(original).hexdigest() == SOURCE_SHA256, "Unexpected RU archive")
    require(sha256(patch).hexdigest() == PATCH_SHA256, "Reviewed patch changed")
    with ZipFile(BytesIO(original)) as before:
        entries = before.infolist()
        names = [entry.filename for entry in entries]
        require(len(names) == 44 and len(set(names)) == len(names), "Archive inventory differs")
        updated = patched_members(before, patch)
        buffer = BytesIO()
        with ZipFile(buffer, "w") as output:
            output.comment = before.comment
            for entry in entries:
                output.writestr(copy(entry), updated.get(entry.filename, before.read(entry)))
        raw = buffer.getvalue()
        with ZipFile(BytesIO(raw)) as after:
            require(after.testzip() is None and after.namelist() == names, "Output CRC or inventory differs")
            require(after.comment == before.comment, "Archive comment differs")
            for entry in entries:
                other = after.getinfo(entry.filename)
                require(all(getattr(entry, key) == getattr(other, key) for key in META), "ZIP metadata differs")
                require(after.read(other) == updated.get(entry.filename, before.read(entry)), "Unexpected member delta")
    with destination.open("xb") as output:
        output.write(raw)
    return {"input_sha256": SOURCE_SHA256, "archive_sha256": sha256(raw).hexdigest(),
            "archive_bytes": len(raw), "members": 44, "changed_members": 3,
            "unchanged_members": 41, "installed": False, "native_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("companion", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.companion, args.output), ensure_ascii=False))


if __name__ == "__main__":
    main()
