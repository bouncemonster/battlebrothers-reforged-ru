#!/usr/bin/env python3
"""Prepare immutable author sources and a local-only checking toolchain.

No package manager, global installation, game installation, upload or publishing.
Already-present exact sources are verified and reused.
"""

from __future__ import annotations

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
BASELINE_TAGS = {
    "camps-3.6.1": "ae4900d8402310fc8a512bec96ff34cefe9af400",
    "background-perks-2.6.2": "c55672f8813543a75ecfbed1a7a37c3466c57f56",
    "hackflows-perks-1.6.3": "f1362065e587ba973f0166be339c8df1413c38fe",
}
TOOL_REPOS = [
    ("rosetta", "https://github.com/Suor/battle-brothers-rosetta.git", "0.5.0", "dde98e99fd95ed0e7474a4328555144b4e913678"),
    ("stdlib", "https://github.com/Suor/battle-brothers-stdlib.git", "2.6", "3dfaa3ae85462aeb0f5892d3475102ce5a1bd50e"),
]
SQ_URL = "https://downloads.sourceforge.net/project/squirrel/squirrel3/squirrel%203.0.7%20stable/squirrel_3_0_7_stable.tar.gz"
SQ_SHA = "c7c2548e2d2d74116303445118e197f585a3a5e6bde06fdfe668c05b1cb43fa2"


def run(command: list[str], cwd: Path = ROOT, timeout: int = 180) -> str:
    result = subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Command failed ({result.returncode}): {command!r}\n{result.stdout}")
    return result.stdout.strip()


def git(repo: Path, *args: str) -> str:
    return run(["git", "-C", str(repo), *args])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    required = ("git", "make", "g++", "zip", "perl", "identify", "bash", "find", "xargs", "awk", "sort")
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
    refs = {lock["tag"]: lock["commit"] for lock in LOCKS} | BASELINE_TAGS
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
    if not sq_binary.exists():
        result = subprocess.run(["make", "sq64"], cwd=sq_source, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
        (logs / "build-squirrel-3.0.7.log").write_text(result.stdout)
        if result.returncode:
            raise RuntimeError("Squirrel build failed; see logs/build-squirrel-3.0.7.log")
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
    result = {"repository": MOD_REPO, "refs": refs, "tool_repositories": tool_refs, "squirrel": {"version": version, "source_url": SQ_URL, "source_sha256": SQ_SHA, "build_command": ["make", "sq64"], "binary": str(sq_binary.relative_to(ROOT)), "binary_sha256": sha256(sq_binary), "provenance_note": "The official GitHub history has no 3.0.7 tag; the official SourceForge 3.0.7 stable source distribution is pinned instead."}}
    (source / "provenance.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": "pinned_sources_and_local_tools_ready", "candidate_tags": [x["tag"] for x in LOCKS], "squirrel": version}, indent=2))


if __name__ == "__main__":
    main()
