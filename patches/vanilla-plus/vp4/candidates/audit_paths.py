#!/usr/bin/env python3
"""Read-only package/source comparison; writes its report beside this script."""

from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT / "source" / "upstream.git"
VP3_EXACT = ROOT.parent / "support/vp3-exact"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(repo), *args])


def source_inventory(key: str, repo: Path, commit: str, folder: str, tag: str) -> dict:
    prefix = folder + "/" if folder else ""
    makefile = git(repo, "show", f"{commit}:{prefix}Makefile").decode()
    source_match = re.search(r"^SOURCES\s*=\s*(.+)$", makefile, re.M)
    assert source_match, f"No explicit SOURCES in {key}"
    roots = source_match.group(1).split()
    include_match = re.search(r"^INCLUDES\s*=\s*(.+)$", makefile, re.M)
    includes = include_match.group(1).split() if include_match else []
    mod_match = re.search(r"^MOD_NAME\s*=\s*(.+)$", makefile, re.M)
    mod_name = mod_match.group(1).strip()
    entries = {}
    all_paths = git(repo, "ls-tree", "-r", "--name-only", commit).decode().splitlines()
    for path in all_paths:
        if not path.startswith(prefix):
            continue
        relative = path[len(prefix):]
        if any(relative == root or relative.startswith(root + "/") for root in roots):
            data = git(repo, "show", f"{commit}:{path}")
            entries[relative] = {"sha256": sha256(data), "bytes": len(data), "source": path, "generated": False}
    for include in includes:
        include_prefix = f"_includes/{include}/"
        for path in all_paths:
            if not path.startswith(include_prefix):
                continue
            relative = PurePosixPath(path[len(include_prefix):])
            target = str(relative.parent / f"i_{mod_name}_{relative.name}")
            assert any(target.startswith(root + "/") for root in roots)
            data = git(repo, "show", f"{commit}:{path}")
            if relative.suffix in (".nut", ".js", ".css"):
                data = data.replace(b"<mod_name>", mod_name.encode())
            assert target not in entries, target
            entries[target] = {"sha256": sha256(data), "bytes": len(data), "source": path, "generated": True}
    return {"key": key, "kind": "pinned_source_inventory_not_installed_archive", "commit": commit, "tag": tag, "roots": roots, "includes": includes, "files": entries}


def zip_inventory(path: Path, key: str) -> dict:
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        names = [name for name in archive.namelist() if not name.endswith("/")]
        assert len(names) == len(set(names))
        assert len(names) == len(set(name.casefold() for name in names)), "Case-folded file collision"
        entries = {name: {"sha256": sha256(archive.read(name)), "bytes": len(archive.read(name))} for name in names}
    display_path = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
    return {"key": key, "kind": "built_candidate_zip", "path": display_path, "sha256": sha256(path.read_bytes()), "files": entries}


def intersection(a: dict, b: dict) -> dict:
    pairs = []
    b_lower = {name.casefold(): name for name in b["files"]}
    for name in sorted(a["files"]):
        other = b_lower.get(name.casefold())
        if other is not None:
            pairs.append({"a_path": name, "b_path": other, "exact_path": name == other, "same_bytes": a["files"][name]["sha256"] == b["files"][other]["sha256"]})
    return {"a": a["key"], "b": b["key"], "overlap_count": len(pairs), "overlaps": pairs}


def main() -> None:
    candidates = [
        zip_inventory(ROOT / "dist/mod_standout_enemies_1.4.1.zip", "standout_enemies"),
        zip_inventory(ROOT / "dist/mod_retinue_ups_1.3.0.zip", "retinue_ups"),
        zip_inventory(ROOT / "dist/mod_AC_2.1.zip", "AC"),
    ]
    baseline = [
        source_inventory("camps_and_artifacts_3.6.1", UPSTREAM, "ae4900d8402310fc8a512bec96ff34cefe9af400", "camps_and_artifacts", "camps-3.6.1"),
        source_inventory("background_perks_2.6.2", UPSTREAM, "c55672f8813543a75ecfbed1a7a37c3466c57f56", "background_perks", "background-perks-2.6.2"),
        source_inventory("hackflows_perks_1.6.3", UPSTREAM, "f1362065e587ba973f0166be339c8df1413c38fe", "hackflows_perks", "hackflows-perks-1.6.3"),
        source_inventory("stdlib_2.6", ROOT / "toolchain/stdlib", "3dfaa3ae85462aeb0f5892d3475102ce5a1bd50e", "", "2.6"),
        source_inventory("rosetta_0.5.0", ROOT / "toolchain/rosetta", "dde98e99fd95ed0e7474a4328555144b4e913678", "", "0.5.0"),
    ]
    comparison = [intersection(a, b) for a, b in itertools.combinations(candidates, 2)]
    baseline_comparison = [intersection(a, b) for a in candidates for b in baseline]
    exact_baseline = []
    if (VP3_EXACT / "final-source/manifest.json").exists():
        vp3_manifest = json.loads((VP3_EXACT / "final-source/manifest.json").read_text())
        for item in vp3_manifest["files"]:
            path = VP3_EXACT / "inputs" / item["file"]
            assert sha256(path.read_bytes()) == item["sha256"], f"VP3 input hash mismatch: {path}"
            inventory = zip_inventory(path, "VP3:" + item["file"])
            inventory["kind"] = "exact_VP3_archive_matching_manifest"
            inventory["version"] = item["version"]
            exact_baseline.append(inventory)
    exact_comparison = [intersection(a, b) for a in candidates for b in exact_baseline]
    output = {
        "scope": "File paths, including case-insensitive collisions; directories do not count as conflicts.",
        "limits": [
            "The 3 candidate ZIP inventories are exact final archive inventories.",
            "Baseline inventories are computed from pinned source Makefile SOURCES and generated INCLUDES, not the actual installed VP3 ZIPs.",
            "Exact VP3 inputs are compared separately if present; hashes are verified against its final-source manifest before any comparison.",
            "The base-game archives and later custom RU overlays are not included. Availability of the 10 exact VP3 inputs does not imply they are installed or runtime-verified.",
            "Disjoint paths do not prove hook, balance, serialization, tooltip or save compatibility.",
        ],
        "candidate_comparisons": comparison,
        "baseline_source_comparisons": baseline_comparison,
        "baseline_exact_archive_comparisons": exact_comparison,
        "inventories": candidates + baseline + exact_baseline,
    }
    (ROOT / "path-audit.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"candidate_pairs": len(comparison), "candidate_overlaps": sum(x["overlap_count"] for x in comparison), "baseline_source_pairs": len(baseline_comparison), "baseline_source_overlaps": sum(x["overlap_count"] for x in baseline_comparison), "baseline_exact_pairs": len(exact_comparison), "baseline_exact_overlaps": sum(x["overlap_count"] for x in exact_comparison), "file_counts": {x["key"]: len(x["files"]) for x in candidates + baseline + exact_baseline}}, indent=2))


if __name__ == "__main__":
    main()
