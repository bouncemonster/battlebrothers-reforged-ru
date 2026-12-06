"""Build a private, hash-pinned Vanilla+ add-on pack; never install a profile."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile


def sha256(body):
    return hashlib.sha256(body).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def build_pack(manifest_path, inputs_dir, output_zip):
    manifest_path, inputs_dir, output_zip = map(Path, (manifest_path, inputs_dir, output_zip))
    if output_zip.exists() or output_zip.is_symlink():
        raise FileExistsError(output_zip)
    spec = json.loads(manifest_path.read_text(encoding="utf-8"))
    if spec.get("schema") != 1 or spec.get("profile") != "VP4" or not spec.get("files"):
        raise ValueError("Unsupported or empty VP4 manifest")
    payload, members, receipts = {}, {}, []
    for row in spec["files"]:
        name, expected = row["file"], row["sha256"]
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+\.zip", name)
                or name in payload or not re.fullmatch(r"[a-f0-9]{64}", expected)):
            raise ValueError("Unsafe input filename or invalid SHA-256")
        if row.get("role") not in {"framework", "gameplay", "localization", "fix"}:
            raise ValueError("Unknown archive role")
        source = inputs_dir / name
        if not source.is_file() or source.is_symlink():
            raise ValueError("Missing or unsafe input " + name)
        if source.stat().st_size > 32 * 1024 * 1024:
            raise ValueError("Input exceeds the bounded pack size")
        raw = source.read_bytes()
        if sha256(raw) != expected:
            raise ValueError("SHA-256 mismatch: " + name)
        local_names, scripts = set(), 0
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 128 * 1024 * 1024:
                raise ValueError("Expanded archive exceeds the bounded pack size")
            for item in archive.infolist():
                path = PurePosixPath(item.filename)
                raw_path = item.filename[:-1] if item.is_dir() else item.filename
                canonical = path.as_posix()
                folded = canonical.casefold()
                mode = item.external_attr >> 16
                if (not raw_path or canonical == "." or raw_path != canonical
                        or path.is_absolute() or ".." in path.parts or ":" in item.filename
                        or "\\" in item.filename or "\0" in item.filename
                        or stat.S_ISLNK(mode) or item.flag_bits & 1
                        or folded in local_names):
                    raise ValueError("Unsafe ZIP member: " + item.filename)
                local_names.add(folded)
                if item.is_dir():
                    continue
                body = archive.read(item)  # CRC checked by zipfile.
                member_sha = sha256(body)
                if folded in members and (members[folded]["sha256"] != member_sha
                                          or members[folded]["path"] != canonical):
                    raise ValueError("Conflicting member: " + item.filename)
                members[folded] = {"sha256": member_sha, "archive": name, "path": canonical}
                scripts += item.filename.endswith(".nut")
        payload[name] = raw
        receipts.append({**row, "bytes": len(raw), "members": len(local_names), "squirrel_files": scripts})
    if sum(map(len, payload.values())) > 32 * 1024 * 1024:
        raise ValueError("Combined payload exceeds the bounded pack size")
    report = {"schema": 1, "profile": "VP4", "base": spec.get("base"),
              "state": "prepared", "installed": False, "native_verified": False,
              "private_bundle": True, "files": receipts,
              "gameplay_mod_count": sum(x["role"] == "gameplay" for x in receipts),
              "manifest_sha256": sha256(manifest_path.read_bytes()),
              "member_collisions_with_different_bytes": 0}
    archive_members = {"mods/" + name: raw for name, raw in payload.items()}
    archive_members["profile.json"] = json_bytes(report)
    archive_members["input-manifest.json"] = manifest_path.read_bytes()
    archive_members["README_RU.md"] = (
        "# Battle Brothers Vanilla+ VP4 — частный пакет\n\n"
        "Это подготовленный набор дополнений для отдельной кампании на Original 471. "
        "Сборщик не устанавливает игру и не изменяет существующий профиль.\n\n"
        "Используйте весь закреплённый набор из mods. Legacy Hooks и Modern Hooks "
        "требуются вместе. Rosetta обеспечивает встроенные русские строки. "
        "В состав VP4 входят семь игровых дополнений: Camps and Artifacts, More Backgrounds and Events, Starting Perks by Background, Hackflow’s Perks, Standout Enemies, Retinue Promotions и Accessory Companions. Наши дополнительные модули закрывают 57 отсутствующих русских ключей XBE и исправляют сопротивление проклятию Standout. Не объединяйте этот набор с профилями Reforged или Legends.\n\n"
        "Camps, More Backgrounds и Accessory Companions добавляют объекты в сохранение. Сохраняйте "
        "полный состав модов для этой кампании; откат проверяйте на отдельном "
        "тестовом сохранении. Перечень файлов, источники и SHA записаны в "
        "input-manifest.json. Подготовка пакета не подтверждает запуск игры, "
        "полную русификацию или установку на Steam Deck.\n"
    ).encode("utf-8")
    archive_members["SHA256SUMS.txt"] = "".join(
        sha256(raw) + "  " + name + "\n" for name, raw in sorted(archive_members.items())
    ).encode("ascii")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(archive_members.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    body = stream.getvalue()
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        if archive.testzip() is not None:
            raise ValueError("Final ZIP CRC failure")
    # Exclusive creation preserves any deliverable another owner wrote during preflight.
    with output_zip.open("xb") as target:
        target.write(body)
    if sha256(output_zip.read_bytes()) != sha256(body):
        raise OSError("Final readback differs")
    return {**report, "archive_sha256": sha256(body), "archive_bytes": len(body)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path(__file__).with_name("manifest.json"))
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build_pack(args.manifest, args.inputs, args.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
