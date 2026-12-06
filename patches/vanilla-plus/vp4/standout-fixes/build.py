#!/usr/bin/env python3
"""Compile and package the separate private add-on; no vendor source mutation."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
OUTPUT_NAME = "mod_bbru_vp4_fixes_1.0.0.zip"
STAMP = (2026, 12, 6, 0, 0, 0)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sq", type=Path, required=True, help="Existing Squirrel 3.0.7 executable")
    args = parser.parse_args()
    compiler = args.sq.resolve(strict=True)
    script = SOURCE / "scripts/!mods_preload/mod_bbru_vp4_fixes.nut"
    result = subprocess.run([str(compiler), "-c", str(script)], cwd=work, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (logs / "compile.log").write_text(result.stdout)
    if result.returncode or result.stdout.strip():
        raise RuntimeError(f"Squirrel compilation failed or emitted diagnostics: {result.returncode}\n{result.stdout}")
    output_bytecode = work / "out.cnut"
    if not output_bytecode.exists():
        raise RuntimeError("Compiler did not produce expected out.cnut")
    output_bytecode.unlink()
    files = sorted(path for path in SOURCE.rglob("*") if path.is_file())
    expected = ["NOTICE.txt", "scripts/!mods_preload/mod_bbru_vp4_fixes.nut"]
    if [path.relative_to(SOURCE).as_posix() for path in files] != expected:
        raise RuntimeError("Unexpected source package members")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    records = []
    for repetition in ("a", "b"):
        target = dist / (repetition + "-" + OUTPUT_NAME)
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in files:
                info = zipfile.ZipInfo(path.relative_to(SOURCE).as_posix(), STAMP)
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(target) as archive:
            if archive.testzip() is not None:
                raise RuntimeError("ZIP integrity error")
        records.append({"path": str(target.relative_to(ROOT)), "sha256": sha256(target.read_bytes()), "bytes": target.stat().st_size})
    if records[0]["sha256"] != records[1]["sha256"]:
        raise RuntimeError("Add-on packaging is not deterministic")
    final = dist / OUTPUT_NAME
    final.write_bytes((ROOT / records[0]["path"]).read_bytes())
    report = {
        "mod_id": "mod_bbru_vp4_fixes", "version": "1.0.0", "private": True, "native": False,
        "target": {"mod": "Standout Enemies", "version": "1.4.1", "commit": "586a455ae52df5ca7c450dee0fa791afe3e64dd5"},
        "archive": {"path": str(final.relative_to(ROOT)), "sha256": sha256(final.read_bytes()), "bytes": final.stat().st_size},
        "two_packaging_runs": records, "syntax_exit_code": result.returncode,
        "files": [{"path": path.relative_to(SOURCE).as_posix(), "sha256": sha256(path.read_bytes()), "bytes": path.stat().st_size} for path in files],
        "author_payload_modified": False, "service_tests": "not run by this builder; see ../verification.json", "installed": False, "published": False,
    }
    (ROOT / "manifest.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    (ROOT / "SHA256SUMS").write_text(f'{report["archive"]["sha256"]}  {report["archive"]["path"]}\n')
    print(json.dumps(report["archive"], indent=2))


if __name__ == "__main__":
    main()
