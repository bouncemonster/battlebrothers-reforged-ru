"""Normalize the exact OFF+ 4.0.7 ZIP; preserve payloads and never install it."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import stat
import sys
import zipfile


SOURCE_SHA256 = "3d1df7a6bb7a84c37153b7299c381633ee53d5cf4e819e57764721b61659ba06"
SOURCE_BYTES = 2672922


def validate_members(infos: list[zipfile.ZipInfo]) -> list[tuple[zipfile.ZipInfo, str]]:
    """Validate every path and entry type without extraction or metadata changes."""
    entries, nodes, result = set(), {}, []
    reserved = {"CON", "PRN", "AUX", "NUL"} | {
        prefix + str(number) for prefix in ("COM", "LPT") for number in range(1, 10)
    }
    for info in infos:
        original = info.orig_filename
        name = original.replace("\\", "/")
        directory = name.endswith("/")
        parts = (name[:-1] if directory else name).split("/")
        if (not name or name.startswith("/")
                or any(ord(char) < 32 or ord(char) == 127 or char in ':<>"|?*' for char in name)
                or any(part in ("", ".", "..") or part.endswith((".", " "))
                       or part.split(".", 1)[0].upper() in reserved for part in parts)
                or info.filename.replace("\\", "/") != name):
            raise ValueError("Unsafe ZIP member: " + repr(original))
        if name in entries:
            raise ValueError("Duplicate normalized ZIP member: " + name)
        entries.add(name)
        kind = stat.S_IFMT(info.external_attr >> 16)
        if kind not in (0, stat.S_IFREG, stat.S_IFDIR) or info.external_attr & 0x08:
            raise ValueError("Special ZIP entry: " + name)
        if (kind == stat.S_IFDIR and not directory or kind == stat.S_IFREG and directory
                or info.external_attr & 0x10 and not directory
                or directory and info.file_size != 0):
            raise ValueError("Conflicting ZIP directory metadata: " + name)
        if info.flag_bits & 0x41:
            raise ValueError("Encrypted ZIP member: " + name)
        for index in range(1, len(parts) + 1):
            path = "/".join(parts[:index])
            node = (path, directory or index < len(parts))
            previous = nodes.setdefault(path.casefold(), node)
            if previous != node:
                raise ValueError("Case alias or file/directory conflict: " + name)
        result.append((info, name))
    return result


def _read_members(raw: bytes) -> list[tuple[zipfile.ZipInfo, str, bytes]]:
    """Check all metadata first, then read every payload (including its ZIP CRC)."""
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = validate_members(archive.infolist())
        return [(info, name, archive.read(info)) for info, name in members]


def _write_exclusive(destination: Path, body: bytes) -> None:
    # Keep open outside the cleanup block: a competing existing file is never ours.
    target = destination.open("xb")
    try:
        with target:
            target.write(body)
        if destination.read_bytes() != body:
            raise OSError("Output readback differs")
    except BaseException:
        destination.unlink(missing_ok=True)
        raise


def repack(source: Path, destination: Path) -> dict:
    """Repack only the pinned release into an absent destination and return evidence."""
    source, destination = Path(source), Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if not destination.parent.is_dir() or destination.parent.is_symlink():
        raise ValueError("Missing or unsafe output directory: " + str(destination.parent))
    if source.is_symlink() or not source.is_file():
        raise ValueError("Source must be a regular file, not a symlink: " + str(source))
    if source.stat().st_size != SOURCE_BYTES:
        raise ValueError("Pinned source size mismatch")
    raw = source.read_bytes()
    if len(raw) != SOURCE_BYTES or hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Pinned source SHA-256 mismatch")
    originals = sorted(_read_members(raw), key=lambda row: row[1])
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_STORED, allowZip64=False) as archive:
        for _, name, body in originals:
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.create_version = 20
            info.extract_version = 20
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = (((stat.S_IFDIR | 0o755) << 16) | 0x10) if name.endswith("/") else (
                (stat.S_IFREG | 0o644) << 16)
            archive.writestr(info, body)
    output = stream.getvalue()
    rebuilt = _read_members(output)
    if [(name, body) for _, name, body in rebuilt] != [(name, body) for _, name, body in originals]:
        raise ValueError("Repacked ZIP member bytes differ")
    manifest = []
    for (original, name, body), (_, _, rebuilt_body) in zip(originals, rebuilt):
        manifest.append({"source_path": original.orig_filename, "path": name,
                         "kind": "directory" if name.endswith("/") else "file", "bytes": len(body),
                         "source_sha256": hashlib.sha256(body).hexdigest(),
                         "output_sha256": hashlib.sha256(rebuilt_body).hexdigest()})
    directories = sum(row["kind"] == "directory" for row in manifest)
    receipt = {
        "schema": 1,
        "package": "Of Flesh and Faith+",
        "version": "4.0.7",
        "operation": "path_normalization_only",
        "source": {"bytes": len(raw), "sha256": SOURCE_SHA256},
        "output": {"bytes": len(output), "sha256": hashlib.sha256(output).hexdigest(),
                   "compression": "ZIP_STORED"},
        "counts": {"entries": len(manifest), "files": len(manifest) - directories,
                   "directories": directories, "payload_bytes": sum(row["bytes"] for row in manifest),
                   "changed_names": sum(row["source_path"] != row["path"] for row in manifest),
                   "file_payloads_verified": len(manifest) - directories},
        "members": manifest,
        "integrated_into_vp5": False,
        "installed": False,
        "locale_complete": False,
        "gameplay_verified": False,
        "source_to_cnut_equivalence_verified": False,
    }
    _write_exclusive(destination, output)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Unmodified OFF+ 4.0.7 author ZIP")
    parser.add_argument("--output", type=Path, required=True, help="Absent destination ZIP; its parent must exist")
    args = parser.parse_args()
    try:
        receipt = repack(args.source, args.output)
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
        print("error: " + str(error), file=sys.stderr)
        return 1
    print(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
