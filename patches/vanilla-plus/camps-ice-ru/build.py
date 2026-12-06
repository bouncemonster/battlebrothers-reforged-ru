"""Build the Russian ice-ammo tooltip overlay or verify it against the pinned sources."""

import argparse
from hashlib import sha256
import io
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

BASE = Path(__file__).resolve().parent
SCRIPT = "scripts/!mods_preload/mod_bbru_camps_ice_ru.nut"
UPSTREAM = {
    "scripts/!mods_preload/mod_camps_and_artifacts.nut": "ee5071200a3b91f088433df54d3fdf95c0fe70744d6611f9769895ada924084c",
    "camps_and_artifacts/rosetta_ru.nut": "8d26d25c5f809499a86cdfcaed09bc3d7961fa21bd4fc9dcb1fafefd1b19c0aa",
    "scripts/items/ammo/artifact_ammo.nut": "3283bb0e13fcac8062e2faf6cbcd6efe8f2f3ffc58ea27910d6dc390d9bc866f",
    "scripts/skills/special/campart_ice_ammo.nut": "87a749b203ab63e44bfe0ed3bd4aafae9427c72acd9cc7e42f48fa3c0e6987f0",
}


def package():
    stream = io.BytesIO()
    member = ZipInfo(SCRIPT, (1980, 1, 1, 0, 0, 0))
    member.create_system = 3
    member.external_attr = 0o100644 << 16
    with ZipFile(stream, "w") as archive:
        archive.writestr(member, (BASE / SCRIPT).read_bytes(), ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def verify(args, data):
    for name, digest in UPSTREAM.items():
        if sha256((args.camps / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Different upstream source: {name}")
    with TemporaryDirectory() as tmp, ZipFile(io.BytesIO(data)) as archive:
        if archive.namelist() != [SCRIPT] or archive.testzip() is not None:
            raise ValueError("Unexpected patch archive content")
        patch_script = archive.extract(SCRIPT, tmp)
        env = dict(os.environ, STDLIB_DIR=args.stdlib.resolve().as_posix() + "/",
                   ROSETTA_DIR=args.rosetta.resolve().as_posix() + "/",
                   CAMPS_DIR=args.camps.resolve().as_posix(), CAMPS_FIX=Path(patch_script).as_posix())
        run = subprocess.run([args.squirrel.resolve(), BASE / "test.nut"], capture_output=True,
                             text=True, cwd=tmp, encoding="utf-8", env=env)
        if run.returncode or run.stderr or not re.search(r"^PASS [1-9]\d* checks$", run.stdout, re.M):
            raise RuntimeError(run.stdout + run.stderr)
        print(run.stdout, end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="command", required=True)
    build = command.add_parser("build")
    build.add_argument("output", type=Path)
    test = command.add_parser("verify")
    for option in ("squirrel", "stdlib", "rosetta", "camps"):
        test.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    data = package()
    if args.command == "build":
        args.output.write_bytes(data)
    else:
        verify(args, data)
    print(f"ZIP {len(data)} bytes, SHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
