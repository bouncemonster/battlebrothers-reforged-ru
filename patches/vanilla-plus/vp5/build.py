"""Rebuild the pinned Stronghold delta and a private VP5 pack; never install it."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import types
import zipfile


HERE = Path(__file__).resolve().parent
DEFAULT_RECIPE = HERE / "recipe.json"
VP4_MANIFEST = HERE.parent / "vp4/manifest.json"
VP4_BUILDER = HERE.parent / "vp4/build.py"
MAX_ARCHIVE = 32 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024


def sha256(body):
    return hashlib.sha256(body).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def safe_member(name):
    if not isinstance(name, str):
        raise ValueError("Unsafe ZIP member name")
    path = PurePosixPath(name)
    if (not name or name != path.as_posix() or name == "." or path.is_absolute()
            or ".." in path.parts or ":" in name or "\\" in name or "\0" in name):
        raise ValueError("Unsafe ZIP member: " + name)
    return name


def checked_names(names):
    seen = set()
    for name in names:
        safe_member(name)
        if name.casefold() in seen:
            raise ValueError("Unsafe case-alias member: " + name)
        seen.add(name.casefold())


def check_member_pins(members, pins):
    checked_names(members)
    checked_names(pins)
    if set(members) != set(pins):
        raise ValueError("Unexpected or missing member pin")
    for name, body in members.items():
        if len(body) != pins[name]["bytes"] or sha256(body) != pins[name]["sha256"]:
            raise ValueError("SHA-256 member pin mismatch: " + name)


def patch_members(originals, recipe):
    """Apply byte edits against pinned sources; never alter the source mapping."""
    check_member_pins(originals, recipe["source_members"])
    checked_names(row["path"] for row in recipe["patches"])
    effective, changed = dict(originals), {}
    known_names = {name.casefold(): name for name in originals}
    for row in recipe["patches"]:
        name, source_name = safe_member(row["path"]), safe_member(row["source_path"])
        if name.casefold() in known_names and known_names[name.casefold()] != name:
            raise ValueError("Unsafe case-alias member: " + name)
        if source_name not in originals:
            raise ValueError("Missing source member: " + source_name)
        source = originals[source_name]
        if sha256(source) != row["source_sha256"]:
            raise ValueError("SHA-256 patch source mismatch: " + source_name)
        cursor, last_offset, parts = 0, -1, []
        for edit in row["edits"]:
            offset, length = edit["offset"], edit["delete_bytes"]
            if (type(offset) is not int or type(length) is not int or length < 0
                    or offset < cursor or offset <= last_offset or offset + length > len(source)):
                raise ValueError("Overlapping or out-of-bounds byte edit: " + name)
            removed = source[offset:offset + length]
            if sha256(removed) != edit["removed_sha256"]:
                raise ValueError("SHA-256 removed edit mismatch: " + name)
            if set(edit) == {"offset", "delete_bytes", "removed_sha256", "insert_utf8"}:
                insertion = edit["insert_utf8"].encode("utf-8")
            elif set(edit) == {"offset", "delete_bytes", "removed_sha256", "insert_base64"}:
                insertion = base64.b64decode(edit["insert_base64"], validate=True)
            else:
                raise ValueError("Unsupported byte edit: " + name)
            parts.extend((source[cursor:offset], insertion))
            cursor, last_offset = offset + length, offset
        body = b"".join(parts) + source[cursor:]
        if len(body) != row["bytes"] or sha256(body) != row["sha256"]:
            raise ValueError("SHA-256 patch output mismatch: " + name)
        if name in originals and body == originals[name]:
            raise ValueError("Recipe declares an unchanged member: " + name)
        effective[name], changed[name] = body, body
        known_names[name.casefold()] = name
    check_member_pins(effective, recipe["output_members"])
    counts = {"source_members": len(originals), "changed_members": len(changed),
              "replaced_members": sum(name in originals for name in changed),
              "added_members": sum(name not in originals for name in changed),
              "unchanged_members": sum(body == effective[name] for name, body in originals.items()),
              "effective_members": len(effective)}
    if counts != recipe["counts"]:
        raise ValueError("Recipe member counts do not match its output")
    return effective, changed


def zip_bytes(members):
    checked_names(members)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, body in sorted(members.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    body = stream.getvalue()
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        if archive.testzip() is not None:
            raise ValueError("Output ZIP CRC failure")
    return body


def read_input(path, expected, limit=MAX_ARCHIVE):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("Missing, unsafe or oversized input: " + str(path))
    body = path.read_bytes()
    if sha256(body) != expected:
        raise ValueError("SHA-256 mismatch: " + path.name)
    return body


def build_stronghold(stronghold_zip, recipe_path=DEFAULT_RECIPE):
    recipe = json.loads(Path(recipe_path).read_text(encoding="utf-8"))
    if recipe.get("schema") != 1 or recipe.get("profile") != "VP5":
        raise ValueError("Unsupported VP5 recipe")
    raw = read_input(stronghold_zip, recipe["source"]["sha256"])
    if len(raw) != recipe["source"]["bytes"]:
        raise ValueError("Pinned author archive length mismatch")
    originals = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        checked_names(archive.namelist())
        if sum(item.file_size for item in archive.infolist()) > MAX_EXPANDED:
            raise ValueError("Expanded author archive exceeds size limit")
        for item in archive.infolist():
            if item.is_dir() or stat.S_ISLNK(item.external_attr >> 16) or item.flag_bits & 1:
                raise ValueError("Unsafe ZIP member: " + item.filename)
            originals[item.filename] = archive.read(item)
    effective, changed = patch_members(originals, recipe)
    delta, patched = zip_bytes(changed), zip_bytes(effective)
    for key, body in (("delta", delta), ("output", patched)):
        if sha256(body) != recipe[key]["sha256"] or len(body) != recipe[key]["bytes"]:
            raise ValueError("Pinned " + key + " ZIP differs (check Python/zlib and recipe)")
    return patched, {**recipe["counts"], "source_sha256": sha256(raw),
                     "delta_sha256": sha256(delta), "delta_bytes": len(delta),
                     "archive_sha256": sha256(patched), "archive_bytes": len(patched),
                     "staged": False, "installed": False, "native_verified": False,
                     "round_complete": False, "locale_complete": False}


def new_output(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    if not path.parent.is_dir() or path.parent.is_symlink():
        raise ValueError("Missing or unsafe output directory: " + str(path.parent))
    return path


def write_exclusive(path, body):
    with Path(path).open("xb") as target:
        target.write(body)
    if sha256(Path(path).read_bytes()) != sha256(body):
        raise OSError("Final readback differs")


def build_pack(inputs_dir, stronghold_zip, output_zip, recipe_path=DEFAULT_RECIPE,
               vp4_manifest_path=VP4_MANIFEST):
    output_zip = new_output(output_zip)
    inputs_dir, recipe_path = Path(inputs_dir), Path(recipe_path)
    recipe_raw = recipe_path.read_bytes()
    recipe = json.loads(recipe_raw.decode("utf-8"))
    baseline_raw = read_input(vp4_manifest_path, recipe["vp4"]["manifest_sha256"])
    baseline = json.loads(baseline_raw.decode("utf-8"))
    rows = baseline.get("files", [])
    if (baseline.get("schema") != 1 or baseline.get("profile") != "VP4" or len(rows) != 15
            or {role: sum(row.get("role") == role for row in rows)
                for role in ("gameplay", "framework", "localization", "fix")}
            != {"gameplay": 7, "framework": 5, "localization": 2, "fix": 1}):
        raise ValueError("Expected the exact fifteen-archive VP4 base")
    # Execute the hash-pinned VP4 builder unchanged; do not generate a bytecode cache beside it.
    validator_source = read_input(VP4_BUILDER, recipe["vp4"]["builder_sha256"])
    validator = types.ModuleType("vp4_unchanged_validator")
    validator.__file__ = str(VP4_BUILDER)
    exec(compile(validator_source, str(VP4_BUILDER), "exec"), validator.__dict__)
    with tempfile.TemporaryDirectory(prefix="bbru-vp5-") as temporary:
        stage = Path(temporary)
        for row in rows:
            name = row["file"]
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+\.zip", name):
                raise ValueError("Unsafe input filename")
            raw = read_input(inputs_dir / name, row["sha256"])
            (stage / name).write_bytes(raw)
        stronghold, stronghold_receipt = build_stronghold(stronghold_zip, recipe_path)
        added = {"file": recipe["output"]["file"], "role": "gameplay", "version": "2.18.1",
                 "bbru_revision": "VP5-review-fixed", "sha256": sha256(stronghold),
                 "source": recipe["source"]["url"], "source_sha256": recipe["source"]["sha256"],
                 "notes": "Private patched author archive; 225 scoped RU fields, not complete localization."}
        if (not re.fullmatch(r"[A-Za-z0-9_.-]+\.zip", added["file"])
                or added["file"].casefold() in {row["file"].casefold() for row in rows}):
            raise ValueError("Unsafe or duplicate Stronghold archive filename")
        (stage / added["file"]).write_bytes(stronghold)
        validation_spec = {**baseline, "files": rows + [added]}
        validation_path = stage / "validation-manifest.json"
        validation_path.write_bytes(json_bytes(validation_spec))
        validated_zip = stage / "validated.private.zip"
        validation = validator.build_pack(validation_path, stage, validated_zip)
        # This intermediate is only the reused safety gate, never a delivered VP4/VP5 artifact.
        with zipfile.ZipFile(validated_zip) as archive:
            members = {name: archive.read(name) for name in archive.namelist() if name.startswith("mods/")}
    scope_raw = read_input(HERE / "translation-scope.json", recipe["translation_scope_sha256"])
    manifest = {**baseline, "profile": "VP5", "files": rows + [added],
                "purpose": "Eight gameplay additions including Stronghold base construction, management and defense",
                "based_on": {"profile": "VP4", "manifest_sha256": sha256(baseline_raw)},
                "staged": False, "installed": False, "native_verified": False,
                "round_complete": False, "locale_complete": False}
    manifest_raw = json_bytes(manifest)
    report = {**validation, "profile": "VP5", "state": "prepared_delivery_pending",
              "manifest_sha256": sha256(manifest_raw), "recipe_sha256": sha256(recipe_raw),
              "vp4_manifest_sha256": sha256(baseline_raw),
              "translation_scope_sha256": sha256(scope_raw), "scoped_ru_fields": 225,
              "stronghold": stronghold_receipt, "staged": False, "installed": False,
              "native_verified": False, "round_complete": False, "locale_complete": False}
    if len(report["files"]) != 16 or report["gameplay_mod_count"] != 8:
        raise ValueError("Unexpected VP5 package composition")
    members.update({"profile.json": json_bytes(report), "input-manifest.json": manifest_raw,
                    "vp4-input-manifest.json": baseline_raw, "stronghold-recipe.json": recipe_raw,
                    "translation-scope.json": scope_raw,
                    "README_RU.md": (
                        "# Vanilla+ VP5 — частный подготовленный пакет\n\n"
                        "Восемь игровых дополнений: неизменённые семь из VP4 и Stronghold 2.18.1 "
                        "с закреплёнными исправлениями. Сохранены пять библиотек и три собственных модуля VP4. "
                        "Все 15 входных ZIP VP4 сохранены побайтно.\n\n"
                        "225 выбранных русских полей Stronghold не означают полного перевода. "
                        "Исправлены восстановление состояния фракций и перенос персонажа игрока в гарнизон. "
                        "Сборка не устанавливает профиль. Размещение, установка, откат, игровая приёмка "
                        "и завершение раунда требуют отдельных подтверждений.\n"
                    ).encode("utf-8")})
    members["SHA256SUMS.txt"] = "".join(
        sha256(raw) + "  " + name + "\n" for name, raw in sorted(members.items())
    ).encode("ascii")
    body = zip_bytes(members)
    write_exclusive(output_zip, body)
    return {**report, "archive_sha256": sha256(body), "archive_bytes": len(body)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs-dir", type=Path, help="Directory with the exact fifteen VP4 input ZIPs")
    parser.add_argument("--stronghold-zip", type=Path, required=True)
    parser.add_argument("--recipe", type=Path, default=DEFAULT_RECIPE)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stronghold-only", action="store_true", help="Write only the pinned patched Stronghold ZIP")
    args = parser.parse_args()
    if args.stronghold_only:
        output = new_output(args.output)
        body, receipt = build_stronghold(args.stronghold_zip, args.recipe)
        write_exclusive(output, body)
    else:
        if args.inputs_dir is None:
            parser.error("--inputs-dir is required for the full VP5 package")
        receipt = build_pack(args.inputs_dir, args.stronghold_zip, args.output, args.recipe)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
