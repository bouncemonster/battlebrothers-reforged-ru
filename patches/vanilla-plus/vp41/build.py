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


# Immutable game-input contract for the public VP4.1 packaging entrypoint.
# Status and evidence fields may evolve; these exact gameplay bytes may not.
EXPECTED_INPUTS = {
    "mod_hooks.zip": [
        "0461ea3f457a798e6af2082ecbe6e058f5917e70f4487a1298160161b0a8d38c",
        "framework"
    ],
    "mod_modern_hooks-0.7.0.zip": [
        "65a64f9b8a8a3b868a3ec6cebe8d190923fb1aa072279514c52d77aa227891c1",
        "framework"
    ],
    "mod_msu-1.9.0.zip": [
        "1ba9c3e1131c308c1eef41711a134a49ce2d7d04c55df0e32b7e05a5230fe291",
        "framework"
    ],
    "mod_stdlib_2.6.zip": [
        "9063c5661f5f0b57f92283a5320288035001eb5793505c5e1e4c570018b3a437",
        "framework"
    ],
    "mod_rosetta_0.5.0.zip": [
        "110bf86cc3a276d7ca79267273755163d6650cf11c7a7ae34dca0a7d7c3ec092",
        "framework"
    ],
    "mod_camps_and_artifacts_3.6.1.zip": [
        "07d53de4782cd268b4439d05ad3dcca5306a4bb02e79d457c68973cbdf1e1afa",
        "gameplay"
    ],
    "mod_backgrounds_and_events_0.9.zip": [
        "36ab8d2e58e9d513d67457631b2902cf8c138f11f794e27072e3c778eb3c9229",
        "gameplay"
    ],
    "mod_background_perks_2.6.2.zip": [
        "a7a539b9615f45e11cb1c58ab1be1bce10901229cf199a5e1ad3a5cac2c2db9b",
        "gameplay"
    ],
    "mod_hackflows_perks_1.6.3.zip": [
        "7ede354e91313ebd1abd50fb33f72c16ffdee5bdf910edda0d02a2df4e6d9229",
        "gameplay"
    ],
    "mod_bbru_camps_ice_ru_1.0.0.zip": [
        "4967ec4994404960e250ff1dddd8460253138060956f5ae8fc8c9cc3df455ba2",
        "localization"
    ],
    "mod_standout_enemies_1.4.1.zip": [
        "092794a61bffb02d76b09af665bcd324663d6d138553edbe5cf41e707ce66121",
        "gameplay"
    ],
    "mod_retinue_ups_1.3.0.zip": [
        "6d1eb332a532d5d76b4858a3db709a45e94ba68d25dbf2824c32f58cfa994737",
        "gameplay"
    ],
    "mod_AC_2.1.zip": [
        "9dca6f3b185c7995cbe0ec80d280233d697c4a787b06beee41fcbc0b3fc97360",
        "gameplay"
    ],
    "mod_bbru_xbe_ru_1.0.0.zip": [
        "ee29b847240628fc5cc408531b008a209f05b0ddca6fbdab8dde6e5ceed7bf50",
        "localization"
    ],
    "mod_bbru_vp4_fixes_1.0.0.zip": [
        "fee1073e97331d052cb0c19400e938477f399492e33c3023f9994f41bfda3a55",
        "fix"
    ],
    "mod_druid_0.5.2.zip": [
        "c8b43aa2716f7d7f9fd475ac3275588c42b8a2c0813fa44a3fc89dfd1a138e29",
        "gameplay"
    ],
    "mod_necro_0.5.2.zip": [
        "3761f05593604756b9290d59895d2c4ef256c1c51e5ec32dcabc5c0ea8811987",
        "gameplay"
    ],
    "mod_bbru_vp41_ru_1.0.0.zip": [
        "c20c96ea6b49f4c712feadefcfe210ea374e5555d2b4b30896fdef50bda91dfe",
        "localization"
    ]
}
EXPECTED_BASE = "Original 471 / ZoG 2.94 / Battle Brothers 1.5.2.3"


def validate_profile_contract(spec):
    rows = spec.get("files")
    if (spec.get("schema") != 1 or spec.get("profile") != "VP4.1"
            or spec.get("base") != EXPECTED_BASE or not isinstance(rows, list)
            or len(rows) != len(EXPECTED_INPUTS)):
        raise ValueError("VP4.1 input contract mismatch")
    seen = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("file"), str):
            raise ValueError("VP4.1 input contract mismatch")
        name = row["file"]
        if name in seen or name not in EXPECTED_INPUTS:
            raise ValueError("VP4.1 input contract mismatch")
        seen[name] = [row.get("sha256"), row.get("role")]
    if seen != EXPECTED_INPUTS:
        raise ValueError("VP4.1 input contract mismatch")


def build_pack(manifest_path, inputs_dir, output_zip):
    manifest_bytes = Path(manifest_path).read_bytes()
    spec = json.loads(manifest_bytes)
    validate_profile_contract(spec)
    return _build_pack(manifest_path, inputs_dir, output_zip, manifest_bytes=manifest_bytes)


def _build_pack(manifest_path, inputs_dir, output_zip, *, manifest_bytes=None):
    manifest_path, inputs_dir, output_zip = map(Path, (manifest_path, inputs_dir, output_zip))
    if output_zip.exists() or output_zip.is_symlink():
        raise FileExistsError(output_zip)
    if manifest_bytes is None:
        manifest_bytes = manifest_path.read_bytes()
    spec = json.loads(manifest_bytes)
    if spec.get("schema") != 1 or spec.get("profile") != "VP4.1" or not spec.get("files"):
        raise ValueError("Unsupported or empty VP4.1 manifest")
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
    report = {"schema": 1, "profile": "VP4.1", "base": spec.get("base"),
              "state": "prepared", "installed": False, "native_verified": False,
              "private_bundle": True, "files": receipts,
              "gameplay_mod_count": sum(x["role"] == "gameplay" for x in receipts),
              "manifest_sha256": sha256(manifest_bytes),
              "member_collisions_with_different_bytes": 0}
    archive_members = {"mods/" + name: raw for name, raw in payload.items()}
    archive_members["profile.json"] = json_bytes(report)
    archive_members["input-manifest.json"] = manifest_bytes
    archive_members["README_RU.md"] = (
        "# Battle Brothers Vanilla+ VP4.1 — частный кандидат\n\n"
        "Это подготовленный набор дополнений для отдельной кампании на Original 471. "
        "Сборщик не устанавливает игру и не изменяет существующий профиль.\n\n"
        "Используйте весь закреплённый набор из mods. Legacy Hooks и Modern Hooks "
        "требуются вместе. Rosetta обеспечивает встроенные русские строки. "
        "В составе девять игровых дополнений: Camps and Artifacts, More Backgrounds and Events, Starting Perks by Background, Hackflow’s Perks, Standout Enemies, Retinue Promotions, Accessory Companions, Proper Druid 0.5.2 и Proper Necromancer 0.5.2. Все пятнадцать архивов VP4 сохранены побайтно. Русские словари двух новых модов взяты у автора. Отдельная собственная правка добавляет пропущенный пробел в одном описании некроманта. Не объединяйте этот набор с Reforged, Legends или непроверенным Stronghold VP5.\n\n"
        "Camps, More Backgrounds, Accessory Companions, Druid и Necromancer добавляют объекты в сохранение. Для кандидата нужна отдельная новая кампания; удалять моды из её состава после создания нельзя. Сохраняйте "
        "полный состав модов для этой кампании; откат проверяйте на отдельном "
        "тестовом сохранении. Перечень файлов, источники и SHA записаны в "
        "input-manifest.json. Подготовка пакета не подтверждает запуск игры, "
        "полную русификацию или установку на Steam Deck.\n"
    ).encode("utf-8")
    # Preserve the selected author license notices outside the immutable game ZIPs.
    notice_root = Path(__file__).with_name("author-build")
    for name in ("SOURCE_NOTICES.md", "notices/druid-0.5.2-LICENSE.txt", "notices/necro-0.5.2-LICENSE.txt"):
        notice = notice_root / name
        if not notice.is_file() or notice.is_symlink():
            raise ValueError("Missing author notice: " + name)
        archive_members["notices/" + notice.name] = notice.read_bytes()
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
