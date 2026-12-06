#!/usr/bin/env python3
"""Build pinned private candidates with their original author makefiles.

No install/upload targets are invoked. Failed author gates never produce a
release-qualified archive. ZIP metadata normalization preserves every payload
byte and uses the pinned commit timestamp. All writes stay beneath this file.
"""

from __future__ import annotations

import datetime as dt
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import re
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT / "source" / "upstream.git"
LOCKS = [
    {"key": "standout_enemies", "name": "Standout Enemies", "version": "1.4.1", "tag": "standout-enemies-1.4.1", "commit": "586a455ae52df5ca7c450dee0fa791afe3e64dd5", "roots": ["scripts"], "includes": []},
    {"key": "retinue_ups", "name": "Retinue Promotions", "version": "1.3.0", "tag": "retinue-ups-1.3.0", "commit": "44c341f2ad7d9c72a16bf8eed68cbc34a3ca1b5c", "roots": ["gfx", "retinue_ups", "scripts", "ui"], "includes": ["levelup_changes"]},
    {"key": "AC", "name": "Accessory Companions (fixed by hackflow)", "version": "2.1", "tag": "ac-2.1", "commit": "46d214cf3f375df56d791fa7cbb45a0dadbd4912", "roots": ["gfx", "scripts", "ui"], "includes": []},
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)


def git(*args: str, cwd: Path = REPO) -> str:
    result = run(["git", *args], cwd)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout.strip()


def create_tree(target: Path, lock: dict) -> None:
    if target.exists():
        raise RuntimeError(f"Refusing to overwrite an existing build tree: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    git("worktree", "add", "--detach", "--no-checkout", str(target), lock["commit"])
    git("sparse-checkout", "set", "--no-cone", "/*", "!/*/", f'/{lock["key"]}/', "/_includes/", "/_scripts/", "/_docs/", cwd=target)
    git("checkout", "--detach", lock["commit"], cwd=target)
    assert git("rev-parse", "HEAD", cwd=target) == lock["commit"]
    config = [
        f"STDLIB_DIR={ROOT / 'toolchain' / 'stdlib'}/",
        f"ROSETTA_DIR={ROOT / 'toolchain' / 'rosetta'}/",
        f"DATA_DIR={ROOT / 'never-install'}/",
        f"SCRIPTS_DIR={ROOT / 'unavailable-game-scripts'}/",
        f"LOG_FILE={ROOT / 'unavailable-game-log.html'}",
    ]
    (target / ".env").write_text("\n".join(config) + "\n")


def normalize_zip(source: Path, destination: Path, epoch: int) -> dict:
    stamp = dt.datetime.fromtimestamp(epoch, dt.timezone.utc)
    date_time = (stamp.year, stamp.month, stamp.day, stamp.hour, stamp.minute, stamp.second // 2 * 2)
    destination.parent.mkdir(parents=True, exist_ok=True)
    entries = []
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9, strict_timestamps=True) as dst:
        names = src.namelist()
        assert len(names) == len(set(names)), "Duplicate ZIP members"
        for name in sorted(names):
            assert not name.startswith("/") and ".." not in Path(name).parts
            data = src.read(name)
            info = zipfile.ZipInfo(name, date_time)
            info.create_system = 3
            is_directory = name.endswith("/")
            info.external_attr = ((stat.S_IFDIR | 0o755) if is_directory else (stat.S_IFREG | 0o644)) << 16
            if is_directory:
                info.external_attr |= 0x10
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            entries.append({"path": name, "bytes": len(data), "sha256": sha256(data), "directory": is_directory})
    with zipfile.ZipFile(destination) as check:
        assert check.testzip() is None
        for entry in entries:
            assert sha256(check.read(entry["path"])) == entry["sha256"]
    return {"path": str(destination.relative_to(ROOT)), "sha256": sha256(destination.read_bytes()), "bytes": destination.stat().st_size, "uncompressed_bytes": sum(x["bytes"] for x in entries), "file_count": sum(not x["directory"] for x in entries), "entries": entries}


def build_one(lock: dict, repetition: str) -> dict:
    work = ROOT / "work" / repetition / lock["key"]
    create_tree(work, lock)
    mod = work / lock["key"]
    epoch = int(git("show", "-s", "--format=%ct", lock["commit"]))
    tmp = ROOT / "work" / repetition / "tmp"
    tmp.mkdir(exist_ok=True)
    env = dict(os.environ)
    env.update({"PATH": str(ROOT / "toolchain" / "bin") + os.pathsep + os.environ["PATH"], "TZ": "UTC", "LC_ALL": "C.UTF-8", "TMPDIR": str(tmp), "PYTHONDONTWRITEBYTECODE": "1", "SOURCE_DATE_EPOCH": str(epoch)})
    command = ["make", "zip"]
    result = run(command, mod, env)
    log = ROOT / "logs" / f'{repetition}-{lock["key"]}-author-make-zip.log'
    log.write_text(result.stdout)
    record = {**lock, "repetition": repetition, "source_date_epoch": epoch, "worktree": str(work.relative_to(ROOT)), "author_command": command, "author_exit_code": result.returncode, "author_log": str(log.relative_to(ROOT)), "status": "author_build_passed" if result.returncode == 0 else "author_build_blocked", "archive": None}
    archives = sorted(mod.glob("mod_*.zip"))
    if result.returncode == 0:
        if len(archives) != 1:
            raise RuntimeError(f'Expected exactly one author ZIP for {lock["key"]}: {archives}')
        expected_name = f'mod_{lock["key"]}_{lock["version"]}.zip'
        if archives[0].name != expected_name:
            raise RuntimeError(f'Author tag naming selected an unexpected archive: {archives[0].name}; expected {expected_name}')
        record["author_archive"] = {"path": str(archives[0].relative_to(ROOT)), "sha256": sha256(archives[0].read_bytes()), "bytes": archives[0].stat().st_size}
        record["archive"] = normalize_zip(archives[0], ROOT / "dist" / repetition / archives[0].name, epoch)
    elif archives:
        record["unexpected_archives"] = [str(x.relative_to(ROOT)) for x in archives]
    record["tracked_diff_after_build"] = git("diff", "--name-only", lock["commit"], "--", lock["key"], cwd=work)
    print(json.dumps({"mod": lock["name"], "repetition": repetition, "status": record["status"], "exit_code": result.returncode, "log": record["author_log"], "archive": record["archive"]["sha256"] if record["archive"] else None}), flush=True)
    if result.returncode:
        print("\n".join(result.stdout.splitlines()[-12:]), flush=True)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-prefix", default="build", help="New clean run prefix, for example verify; existing build trees are never overwritten")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", args.run_prefix):
        parser.error("--run-prefix must start with a lowercase letter and contain only lowercase letters, digits, '_' or '-'")
    repetitions = (f"{args.run_prefix}-a", f"{args.run_prefix}-b")
    report_path = ROOT / f"{args.run_prefix}-results.json"
    occupied = [ROOT / "work" / repetition for repetition in repetitions if (ROOT / "work" / repetition).exists()]
    if occupied or report_path.exists():
        parser.error(f"Refusing to overwrite an existing run. Choose a new --run-prefix. Occupied: {occupied}; report exists: {report_path.exists()}")
    (ROOT / "logs").mkdir(exist_ok=True)
    results = []
    for repetition in repetitions:
        for lock in LOCKS:
            results.append(build_one(lock, repetition))
            report_path.write_text(json.dumps({"results": results}, indent=2, ensure_ascii=False) + "\n")
    reproduced = []
    for lock in LOCKS:
        a, b = [x for x in results if x["key"] == lock["key"]]
        ok = a["archive"] is not None and b["archive"] is not None and not a["tracked_diff_after_build"] and not b["tracked_diff_after_build"] and a["archive"]["sha256"] == b["archive"]["sha256"] and a["archive"]["entries"] == b["archive"]["entries"]
        reproduced.append({"key": lock["key"], "two_clean_author_builds_passed": a["author_exit_code"] == b["author_exit_code"] == 0, "normalized_archive_sha256_equal": ok})
        if ok:
            target = ROOT / "dist" / Path(a["archive"]["path"]).name
            shutil.copyfile(ROOT / a["archive"]["path"], target)
    output = {"repository": "https://github.com/Suor/battle-brothers-mods.git", "scope": "private local candidates only; no install and no public release", "archive_normalization": "Sorted member names; pinned commit UTC timestamp rounded down to ZIP two-second resolution; Unix regular files 0644/directories 0755; no extra/comment fields; Python deflate level 9; payload bytes unchanged", "results": results, "reproducibility": reproduced}
    report_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(reproduced, indent=2))
    if not all(item["normalized_archive_sha256_equal"] for item in reproduced):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
