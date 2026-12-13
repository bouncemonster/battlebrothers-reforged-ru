#!/usr/bin/env python3
"""Prepare immutable author sources and a local-only checking toolchain.

No package manager, global installation, game installation, upload or publishing.
Already-present exact sources are verified and reused.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

from build_candidates import LOCKS, ROOT

MOD_REPO = "https://github.com/Suor/battle-brothers-mods.git"
TOOL_REPOS = [
    ("rosetta", "https://github.com/Suor/battle-brothers-rosetta.git", "0.5.0", "dde98e99fd95ed0e7474a4328555144b4e913678"),
    ("stdlib", "https://github.com/Suor/battle-brothers-stdlib.git", "2.6", "3dfaa3ae85462aeb0f5892d3475102ce5a1bd50e"),
]
SQ_URL = "https://downloads.sourceforge.net/project/squirrel/squirrel3/squirrel%203.0.7%20stable/squirrel_3_0_7_stable.tar.gz"
SQ_SHA = "c7c2548e2d2d74116303445118e197f585a3a5e6bde06fdfe668c05b1cb43fa2"
SQ_VERIFIED_BINARY_SHA = "a0380c59b28159b42b469cf9eeb8b1499c4e802e804395dcf666a9ccb20bb99a"


def run(command: list[str], cwd: Path = ROOT, timeout: int = 180) -> str:
    result = subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Command failed ({result.returncode}): {command!r}\n{result.stdout}")
    return result.stdout.strip()


def git(repo: Path, *args: str) -> str:
    return run(["git", "-C", str(repo), *args])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_squirrel_source(archive: Path, tree_root: Path) -> dict:
    if sha256(archive) != SQ_SHA:
        raise RuntimeError("Official Squirrel source archive SHA-256 mismatch")
    counts = {"files": 0, "directories": 0}
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            relative = Path(member.name)
            target = tree_root / relative
            if relative.is_absolute() or ".." in relative.parts or not target.resolve().is_relative_to(tree_root.resolve()):
                raise RuntimeError(f"Unsafe Squirrel source member: {member.name}")
            if target.is_symlink():
                raise RuntimeError(f"Squirrel source member is a symlink: {member.name}")
            if member.isdir():
                if not target.is_dir():
                    raise RuntimeError(f"Missing Squirrel source directory: {member.name}")
                counts["directories"] += 1
            elif member.isfile():
                source = tar.extractfile(member)
                if not target.is_file() or source is None or target.read_bytes() != source.read():
                    raise RuntimeError(f"Squirrel source bytes differ from pinned archive: {member.name}")
                counts["files"] += 1
            else:
                raise RuntimeError(f"Unsupported pinned Squirrel source member type: {member.name}")
    return counts


def verify_squirrel_binary(binary: Path) -> None:
    if binary.is_symlink() or not binary.is_file() or sha256(binary) != SQ_VERIFIED_BINARY_SHA:
        raise RuntimeError("Unverified Squirrel binary blocked before execution. Only the recorded Linux x86_64 runtime SHA is accepted; other compiler/platform outputs require separate verification.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources-only", action="store_true", help="Fetch and verify sources, then stop before executing any author make target")
    args = parser.parse_args()
    required = ("git", "make", "gcc", "g++", "ar", "zip", "perl", "identify", "bash", "find", "xargs", "awk", "sort", "grep", "mktemp", "tee")
    missing = [command for command in required if shutil.which(command) is None]
    if missing:
        raise RuntimeError(f"Missing existing host tools; no automatic installation attempted: {missing}")
    source = ROOT / "source"
    tools = ROOT / "toolchain"
    logs = ROOT / "logs"
    for path in (source, tools, logs):
        path.mkdir(exist_ok=True)
    bare = source / "upstream.git"
    if not bare.exists():
        run(["git", "init", "--bare", str(bare)])
        git(bare, "remote", "add", "origin", MOD_REPO)
    refs = {lock["tag"]: lock["commit"] for lock in LOCKS}
    for tag, commit in refs.items():
        has_ref = subprocess.run(["git", "-C", str(bare), "rev-parse", "--verify", f"refs/tags/{tag}"], text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if has_ref.returncode:
            git(bare, "fetch", "--depth=1", MOD_REPO, f"refs/tags/{tag}:refs/tags/{tag}")
        actual = git(bare, "rev-parse", f"refs/tags/{tag}^{{commit}}")
        if actual != commit:
            raise RuntimeError(f"Pinned ref mismatch for {tag}: expected {commit}, got {actual}")
    for lock in LOCKS:
        target = source / lock["key"]
        if not target.exists():
            git(bare, "worktree", "add", "--detach", "--no-checkout", str(target), lock["commit"])
            git(target, "sparse-checkout", "set", "--no-cone", "/*", "!/*/", f'/{lock["key"]}/', "/_includes/", "/_scripts/", "/_docs/")
            git(target, "checkout", "--detach", lock["commit"])
        if git(target, "rev-parse", "HEAD") != lock["commit"]:
            raise RuntimeError(f"Existing source tree is not at the pinned commit: {target}")
        if git(target, "diff", "--name-only", lock["commit"]):
            raise RuntimeError(f"Existing tracked author source is modified: {target}")
    tool_refs = []
    for key, url, tag, commit in TOOL_REPOS:
        target = tools / key
        if not target.exists():
            run(["git", "clone", "--depth=1", "--branch", tag, url, str(target)])
        if git(target, "rev-parse", "HEAD") != commit or git(target, "rev-parse", f"{tag}^{{commit}}") != commit:
            raise RuntimeError(f"Pinned tool source mismatch: {target}")
        if git(target, "diff", "--name-only", commit):
            raise RuntimeError(f"Existing tracked tool source is modified: {target}")
        tool_refs.append({"key": key, "repository": url, "tag": tag, "commit": commit})
    archive = tools / "squirrel_3_0_7_stable.tar.gz"
    if not archive.exists():
        with urllib.request.urlopen(SQ_URL, timeout=60) as response:
            archive.write_bytes(response.read())
    if sha256(archive) != SQ_SHA:
        raise RuntimeError("Official Squirrel source archive SHA-256 mismatch")
    sq_root = tools / "squirrel-3.0.7"
    if not sq_root.exists():
        sq_root.mkdir()
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(sq_root, filter="data")
    sq_source = sq_root / "SQUIRREL3"
    sq_binary = sq_source / "bin/sq"
    source_verification = verify_squirrel_source(archive, sq_root)
    if sq_binary.exists() or sq_binary.is_symlink():
        verify_squirrel_binary(sq_binary)
    if args.sources_only:
        print(json.dumps({"status": "pinned_sources_ready_no_make_executed", "candidate_tags": [x["tag"] for x in LOCKS], "makefiles_to_read": [str(source / x["key"] / "Makefile.common") for x in LOCKS] + [str(source / x["key"] / x["key"] / "Makefile") for x in LOCKS] + [str(p) for p in sorted(sq_source.rglob("Makefile"))]}, indent=2))
        return
    if not sq_binary.exists():
        env = dict(os.environ)
        for key in ("MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS", "MAKEFILES", "BASH_ENV", "ENV"):
            env.pop(key, None)
        (tools / "tmp").mkdir(exist_ok=True)
        env.update({"TMPDIR": str(tools / "tmp"), "LC_ALL": "C.UTF-8"})
        with (logs / "build-squirrel-3.0.7.log").open("w") as stream:
            stream.write(f"cwd: {sq_source}\ncommand: make sq64\n")
            stream.flush()
            try:
                result = subprocess.run(["make", "sq64"], cwd=sq_source, env=env, text=True, stdout=stream, stderr=subprocess.STDOUT, timeout=180)
            except subprocess.TimeoutExpired:
                stream.write("\nBuild timed out after 180 seconds.\n")
                result = subprocess.CompletedProcess(["make", "sq64"], 124)
        if result.returncode:
            raise RuntimeError("Squirrel build failed; see logs/build-squirrel-3.0.7.log")
    verify_squirrel_binary(sq_binary)
    version = run([str(sq_binary), "-v"])
    if "Squirrel 3.0.7 stable" not in version:
        raise RuntimeError(f"Unexpected Squirrel runtime: {version}")
    bin_dir = tools / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, target in (("squirrel", sq_binary), ("rosetta", tools / "rosetta/rosetta.py")):
        link = bin_dir / name
        if link.is_symlink() or link.exists():
            if link.resolve() != target.resolve():
                raise RuntimeError(f"Existing tool link points somewhere else: {link}")
        else:
            link.symlink_to(os.path.relpath(target, bin_dir))
    result = {"repository": MOD_REPO, "refs": refs, "tool_repositories": tool_refs, "squirrel": {"version": version, "source_url": SQ_URL, "source_sha256": SQ_SHA, "source_members_verified": source_verification, "build_command": ["make", "sq64"], "binary": str(sq_binary.relative_to(ROOT)), "binary_sha256": sha256(sq_binary), "binary_acceptance": "Exact independently verified Linux x86_64 binary SHA; other build/platform outputs are blocked pending separate verification", "provenance_note": "The official GitHub history has no 3.0.7 tag; the official SourceForge 3.0.7 stable source distribution is pinned instead."}}
    (source / "provenance.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": "pinned_sources_and_local_tools_ready", "candidate_tags": [x["tag"] for x in LOCKS], "squirrel": version}, indent=2))


if __name__ == "__main__":
    main()
