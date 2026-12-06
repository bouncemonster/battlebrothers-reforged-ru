#!/usr/bin/env python3
"""Repack the pinned private Original471 bundle with revised instructions only."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import zipfile

SOURCE_SHA256 = "ea5a80dd958425453a28165df44a4157242f28aa3198f4ee8266623a33a8a0a1"
PREFIX = "BBRU_Original_DLC_471/"
MEMBERS = {
    "CREDITS_AND_SOURCE.md": "1a7ec78559197254e013c8f6df703739c5ce299936574678e54373a321ab1f96",
    "README_RU.md": "9783f1cd921d35a8f176c5b4c54821d2662a286f4b76416e453b708210b9bab3",
    "SHA256SUMS.txt": "8d65e3d7ca4fc183e50ca66cb38ed7570162581f47300ab1df308f09c9296f44",
    "install_original.py": "cb7148cf34d1a028ace0f1c692c1e4445e7927c6c677da6e38b502f24565dae0",
    "launch.cmd": "95d8fe8f77e0014eabebf745b3a9df0cb5cdd07fa356793cc368bd688168c9ae",
    "launch.sh": "1792a0b929d8a158e715e20d641ff3440ae39c122ef61f38ab042936a31245b0",
    "patch_manifest.json": "99adf32cd9b1e06decbaaccf26b92df48936f61b4862e8f7186168ba958db195",
}


def sha(body):
    return hashlib.sha256(body).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksums(payloads):
    return "".join(f"{sha(payloads[name])}  {name}\n"
                   for name in sorted(payloads) if name != "SHA256SUMS.txt").encode("utf-8")


def build(source, readme, output_dir):
    require(source.is_file() and not source.is_symlink(), "Source ZIP must be an ordinary file")
    source_bytes = source.read_bytes()
    require(sha(source_bytes) == SOURCE_SHA256, "Source ZIP fingerprint changed")
    require(readme.is_file() and not readme.is_symlink(), "Revised README is missing")
    revised = readme.read_bytes()
    require(revised and sha(revised) != MEMBERS["README_RU.md"], "README must actually change")
    revised.decode("utf-8")
    require(not output_dir.exists() and not output_dir.is_symlink(), "Output already exists")

    with zipfile.ZipFile(source) as old:
        names = old.namelist()
        require(names == [PREFIX + name for name in MEMBERS], "Unexpected archive members or order")
        require(old.testzip() is None, "Source ZIP failed CRC")
        before = {name: old.read(PREFIX + name) for name in MEMBERS}
        require(all(sha(before[name]) == digest for name, digest in MEMBERS.items()),
                "A source member changed")
        require(before["SHA256SUMS.txt"] == checksums(before), "Source checksums disagree")
        after = dict(before)
        after["README_RU.md"] = revised
        after["SHA256SUMS.txt"] = checksums(after)
        output_dir.mkdir(parents=True)
        archive = output_dir / "BBRU_Original_DLC_471_docs485_RU_private.zip"
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as new:
            new.comment = old.comment
            for name in MEMBERS:
                info = copy.copy(old.getinfo(PREFIX + name))
                new.writestr(info, after[name], compress_type=info.compress_type, compresslevel=9)

    with zipfile.ZipFile(archive) as check:
        require(check.namelist() == names and check.testzip() is None, "Output ZIP failed integrity")
        require(all(check.read(PREFIX + name) == body for name, body in after.items()),
                "Output member readback differs")
    require(source.read_bytes() == source_bytes, "Source ZIP changed during the operation")
    changed = [name for name in MEMBERS if before[name] != after[name]]
    require(changed == ["README_RU.md", "SHA256SUMS.txt"], "Only documentation/checksums may change")
    for name in ("README_RU.md", "CREDITS_AND_SOURCE.md", "SHA256SUMS.txt"):
        (output_dir / name).write_bytes(after[name])
    result = {
        "schema": 1,
        "documentation_revision": 485,
        "translation_revision": 471,
        "installer_revision": 471,
        "private_bundle": True,
        "archive": archive.name,
        "sha256": sha(archive.read_bytes()),
        "bytes": archive.stat().st_size,
        "source_zip_sha256": SOURCE_SHA256,
        "source_preserved": True,
        "crc_verified": True,
        "member_names_and_order_preserved": True,
        "changed_members": changed,
        "unchanged_member_count": len(MEMBERS) - len(changed),
        "members": [{"path": PREFIX + name, "bytes": len(after[name]), "sha256": sha(after[name]),
                     "changed": name in changed} for name in MEMBERS],
        "game_run": False,
        "game_profile_changed": False,
    }
    (output_dir / "bundle485.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8", newline="")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--readme", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.readme, args.output_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
