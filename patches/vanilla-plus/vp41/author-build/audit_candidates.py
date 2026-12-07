#!/usr/bin/env python3
"""Read-only verification of the private candidate build artifacts.

Writes only its JSON result beneath this script. Does not execute any game,
Squirrel, author make target, installation, upload or publishing operation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
EXPECTED = {
    "druid": {"files": 52, "commit": "3b19f145c721e21de33740586cc2eeb8d13ed368", "dictionary_sha256": "87f077ac1d202a28fde33a64f9327301a599ae0724298880dffd4a90b756b098"},
    "necro": {"files": 40, "commit": "b1e3905b20d0376315d86cedc14fa73c5bbf3432", "dictionary_sha256": "3fb20ffd323e53ef58c2359e5490466ad69b135fc563e1b3299a58d1688ec7cb"},
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scoped(relative: str) -> Path:
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise RuntimeError(f"Artifact outside the candidate directory: {relative}")
    return path


def members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or archive.testzip() is not None:
            raise RuntimeError(f"Invalid or duplicate archive members: {path}")
        for name in names:
            if name.startswith("/") or ".." in Path(name).parts:
                raise RuntimeError(f"Unsafe archive member: {name}")
        return {name: archive.read(name) for name in names}


def expected_member_names(repo: Path, key: str, commit: str) -> set[str]:
    makefile = subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:{key}/Makefile"], text=True)
    declarations = re.findall(r"(?m)^SOURCES\s*=\s*([^\n]+)$", makefile)
    if len(declarations) != 1:
        raise RuntimeError(f"Expected one literal author SOURCES declaration: {key}")
    roots = declarations[0].split()
    if not roots or any(not re.fullmatch(r"[A-Za-z0-9_]+", root) for root in roots):
        raise RuntimeError(f"Unsupported author SOURCES expression: {key}")
    names = subprocess.check_output(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", f"{commit}:{key}"], text=True).splitlines()
    return {name for name in names if name.split("/", 1)[0] in roots}


def verify_member_names(actual: set[str], repo: Path, key: str, commit: str) -> None:
    expected = expected_member_names(repo, key, commit)
    if actual != expected:
        raise RuntimeError(f"Payload member set differs from pinned author SOURCES for {key}: missing={sorted(expected - actual)}, unexpected={sorted(actual - expected)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-prefix", default="build")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", args.run_prefix):
        parser.error("Invalid run prefix")
    report = json.loads(scoped(f"{args.run_prefix}-results.json").read_text())
    results = report["results"]
    expected_runs = {(key, f"{args.run_prefix}-{rep}") for key in EXPECTED for rep in ["a", "b"]}
    if len(results) != 4 or {(x["key"], x["repetition"]) for x in results} != expected_runs:
        raise RuntimeError("Expected exactly two runs per pinned candidate")
    audits = []
    for row in results:
        key = row["key"]
        expected = EXPECTED[key]
        if row["commit"] != expected["commit"] or row["author_exit_code"] != 0:
            raise RuntimeError(f"Wrong commit or failed author gate: {key}")
        log = scoped(row["author_log"]).read_text()
        plain_log = re.sub(r"\x1b\[[0-9;]*m", "", log)
        required = ["Syntax OK", "Tests OK", "GFX OK", "Rosetta OK"]
        missing = [marker for marker in required if marker not in plain_log.splitlines()]
        failures = re.findall(r"(?im)^.*(?:Traceback|failed\s+[1-9][0-9]*|AN ERROR HAS OCCURRED|Syntax Error|FAIL:).*$", plain_log)
        if missing or failures:
            raise RuntimeError(f"Author log rejected for {key}: missing={missing}, failures={failures}")
        author = members(scoped(row["author_archive"]["path"]))
        canonical_path = scoped(row["archive"]["path"])
        canonical = members(canonical_path)
        final_path = scoped("dist/" + canonical_path.name)
        if author != canonical or canonical != members(final_path):
            raise RuntimeError(f"Canonicalization changed a member or payload byte: {key}")
        if canonical_path.read_bytes() != final_path.read_bytes():
            raise RuntimeError(f"Final archive differs from clean build: {key}")
        files = {path: data for path, data in canonical.items() if not path.endswith("/")}
        worktree = scoped(row["worktree"])
        verify_member_names(set(canonical), worktree, key, expected["commit"])
        if len(files) != expected["files"]:
            raise RuntimeError(f"Unexpected file count: {key}")
        dictionary_sha256 = sha256(files[f"{key}/rosetta_ru.nut"])
        if dictionary_sha256 != expected["dictionary_sha256"]:
            raise RuntimeError(f"Author Russian dictionary changed: {key}")
        head = subprocess.check_output(["git", "-C", str(worktree), "rev-parse", "HEAD"], text=True).strip()
        tracked_diff = subprocess.check_output(["git", "-C", str(worktree), "diff", "--name-only", expected["commit"]], text=True)
        if head != expected["commit"] or tracked_diff:
            raise RuntimeError(f"Build tree is not the unchanged pinned source: {key}")
        for path, data in files.items():
            blob = subprocess.check_output(["git", "-C", str(worktree), "show", f"{expected['commit']}:{key}/{path}"])
            if data != blob:
                raise RuntimeError(f"Packaged bytes differ from author Git blob: {key}/{path}")
        actual_sha = sha256(canonical_path.read_bytes())
        if actual_sha != row["archive"]["sha256"]:
            raise RuntimeError(f"Recorded archive SHA mismatch: {key}")
        audits.append({"key": key, "repetition": row["repetition"], "file_count": len(files), "sha256": actual_sha, "dictionary_sha256": dictionary_sha256, "required_log_markers_present": True, "failure_markers": [], "member_set_matches_pinned_git_and_author_sources": True, "payload_unchanged_from_author_zip_and_git": True, "tracked_diff": ""})
    output = {"status": "passed", "scope": "artifact and author-gate verification; no native game or complete VP4 integration test", "results": audits}
    scoped(f"{args.run_prefix}-audit.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
