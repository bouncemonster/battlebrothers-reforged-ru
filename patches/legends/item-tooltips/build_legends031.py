#!/usr/bin/env python3
"""Build a private Legends 031 profile from the exact 030 base and reviewed local inputs."""
import argparse
import collections
import hashlib
import io
import json
import re
from pathlib import Path
import zipfile

BASE_SHA = "76db3d495b722a9bd366cc7d36db738247b9965b4a2ba841046b90a6290d6513"
CLASS_GUARD_SHA = "462458bfa92d3e761794b6d953b3a6b0270c1315265b8b1a7caaf458a15e6f78"
QUEUE_PINS = (
    "9f15b7ecde417c22982aac94cf9ef26ffd5c9244de2ae569157fe80af9c27cfd",
    "f6bb8d656125c6c1b358e70df5bfc47037be15e7c3b531cbeca6a0a651bbb344",
)
RUNTIME_SHA = "b4f2f2858e374cba09d7d202b13890ab86748a8a776fe57f77c3d1a95a878e5e"
PRELOAD_SHA = "52c14fe72b8d7c63387d612f79e9c4c45723d45451e1601088d0c158d98966c9"
PRELOAD = "scripts/!mods_preload/zzz_bbru_legends_ru.nut"
RUNTIME = "bbru/legends/item_tooltips.nut"
DATA = "bbru/legends/item_tooltip_data.nut"
OUTPUT = "mod_bbru_legends_ru-19.4.23-0.1.30.zip"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_pin(path, expected):
    value = path.read_bytes()
    if sha(value) != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")
    return value


def rows(content):
    return [json.loads(line) for line in content.decode("utf-8").splitlines()]


def keyed(records):
    result = {}
    for record in records:
        key = record["row_id"]
        if key in result:
            raise ValueError(f"Duplicate row {key}")
        result[key] = record
    return result


def reviewed_data(queue_files, approved_file, expected_review_hash, class_guard_file):
    frozen = []
    for path, digest in zip(queue_files, QUEUE_PINS, strict=True):
        frozen.extend(rows(read_pin(path, digest)))
    decisions = keyed(rows(read_pin(approved_file, expected_review_hash)))
    evidence = keyed(frozen)
    if decisions.keys() != evidence.keys():
        raise ValueError("Editorial decisions and frozen rows differ")
    guards = json.loads(read_pin(class_guard_file, CLASS_GUARD_SHA))
    result = {}
    sources = collections.Counter()
    held = 0
    identities = {}
    for key, source in evidence.items():
        row = decisions[key]
        for field in ("class", "actual_id", "field", "en", "ru_reference", "ru_source"):
            if row[field] != source[field]:
                raise ValueError(f"Changed evidence in {key}, {field}")
        guard = guards.get(source["class"])
        if (not guard or guard["id"] != source["actual_id"]
                or (source["field"] == "Name" and guard["title"] != source["en"])):
            raise ValueError(f"Unknown independent class, ID or stock title in {key}")
        state = row["decision"]
        if state == "held":
            if row["ru_approved"] is not None or not row.get("note", "").strip():
                raise ValueError(f"Incomplete hold {key}")
            held += 1
            continue
        if state != "approved":
            raise ValueError(f"Unresolved row {key}")
        ru = row["ru_approved"]
        origin = row["provenance_after_review"]
        if not isinstance(ru, str) or not ru or ru != ru.strip() or any(ord(c) < 32 for c in ru):
            raise ValueError(f"Invalid approved display value in {key}")
        markers = r"%[a-zA-Z_]\w*%|\[/?(?:color|b|i|u|img|url)(?:=[^\]]+)?\]"
        if not re.search("[А-Яа-яЁё]", ru) or re.findall(markers, source["en"], re.I) != re.findall(markers, ru, re.I):
            raise ValueError(f"Unexpected display markers or language in {key}")
        if (not isinstance(origin, dict) or origin.get("source") != row["ru_source"]
                or origin.get("round") != 489 or not origin.get("editor")
                or origin.get("review") != ("accepted_unchanged" if ru == row["ru_reference"] else "editorially_revised")):
            raise ValueError(f"Missing or inconsistent provenance in {key}")
        owner = source["class"]
        path = owner.removesuffix(".cnut")
        if not path.startswith("scripts/items/") or path == owner or "/named/" in path:
            raise ValueError(f"Invalid concrete class {owner}")
        item_id = source["actual_id"]
        if identities.setdefault(item_id, path) != path:
            raise ValueError(f"Repeated runtime ID {item_id}")
        title = guard["title"]
        if not title:
            raise ValueError(f"Missing independent guard title for {owner}")
        entry = result.setdefault(path, {"ID": item_id, "Title": title, "Name": None, "Description": None})
        if entry["ID"] != item_id or entry[row["field"]] is not None:
            raise ValueError(f"Ambiguous field {key}")
        if row["field"] == "Name":
            entry["Name"] = ru
        elif row["field"] == "Description":
            entry["Description"] = [row["en"], ru]
        else:
            raise ValueError(f"Unsupported field {key}")
        sources[(row["ru_source"], origin["review"])] += 1
    if not result:
        raise ValueError("No approved fields")
    return result, {"approved": sum(sources.values()), "held": held, "classes": len(result),
                    "sources": [{"source": k[0], "review": k[1], "fields": v} for k, v in sorted(sources.items())]}


def literal(value):
    # Squirrel reads UTF-8 bytes verbatim. Escape control characters explicitly.
    if value is None:
        return "null"
    if isinstance(value, list):
        return "[" + ", ".join(literal(s) for s in value) + "]"
    if any(ord(c) < 32 for c in value):
        raise ValueError("Unexpected control byte in a display literal")
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def private_module(data):
    lines = ["// Private generated display data. See the local input manifest.",
             "::BBRULegends.ItemTooltipData <- {"]
    for owner, entry in sorted(data.items()):
        fields = ", ".join(f"{key} = {literal(entry[key])}" for key in ("ID", "Title", "Name", "Description"))
        lines.append(f"    [{literal(owner)}] = {{ {fields} }},")
    lines.append("};")
    return ("\n".join(lines) + "\n").encode()


def build(base, changes):
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(base)) as old, zipfile.ZipFile(output, "w") as new:
        names = old.namelist()
        if len(names) != 29 or len(set(names)) != 29 or PRELOAD not in names or RUNTIME in names or DATA in names:
            raise ValueError("Unexpected original member set")
        for name in sorted(set(names) | set(changes)):
            info = zipfile.ZipInfo(name, (2026, 12, 6, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            new.writestr(info, changes[name] if name in changes else old.read(name),
                         compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    archive = output.getvalue()
    with zipfile.ZipFile(io.BytesIO(base)) as old, zipfile.ZipFile(io.BytesIO(archive)) as new:
        if new.testzip() is not None or len(new.infolist()) != 31:
            raise ValueError("Invalid output ZIP or member count")
        unchanged = [name for name in old.namelist() if new.read(name) == old.read(name)]
        if len(unchanged) != 28 or PRELOAD in unchanged:
            raise ValueError("Unexpected changed base member")
        members = {n: sha(new.read(n)) for n in new.namelist()}
    return archive, members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "queue", "supplement", "approved", "class-guards", "runtime", "preload", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--review-sha256", required=True)
    args = parser.parse_args()
    base = read_pin(args.base, BASE_SHA)
    data, summary = reviewed_data([args.queue, args.supplement], args.approved, args.review_sha256, args.class_guards)
    changes = {PRELOAD: read_pin(args.preload, PRELOAD_SHA), RUNTIME: read_pin(args.runtime, RUNTIME_SHA), DATA: private_module(data)}
    archive, members = build(base, changes)
    receipt = {"schema": 1, "candidate": "Legends031", "module_version": "0.1.30", "private": True,
               "base_sha256": BASE_SHA, "sha256": sha(archive), "bytes": len(archive), "member_count": len(members),
               "unchanged_base_members": 28, "changed": [PRELOAD], "added": [RUNTIME, DATA],
               "sources": {"queues": list(QUEUE_PINS), "class_guards": CLASS_GUARD_SHA, "editorial_decisions": args.review_sha256},
               "fields": summary, "members": members}
    args.output.mkdir()
    (args.output / OUTPUT).write_bytes(archive)
    (args.output / "build.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{OUTPUT}  {len(archive)} bytes  SHA-256 {receipt['sha256']}")


if __name__ == "__main__":
    main()
