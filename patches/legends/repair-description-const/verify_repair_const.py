#!/usr/bin/env python3
"""Run only the repair-Const regression in the existing Windows Squirrel VM.

The VM loads the full pinned adapter. A minimal Hooks fixture exposes its
getDescription wrapper. The pinned upstream function is evaluated with root
this solely to supply the exact EN description; it is not redistributed by
this checker. No game, installation, browser, or package manager is invoked.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

VM_SHA = "d43ce95c07218e54bb2dc01ba682f4ff6bcd9320e220a0036573399537fba09b"
VM_DLLS = {
    "libsquirrel.dll": "bc2ca505248852f0f19da87b2a786e55befbe4036ec7d905a51b2b73547a068d",
    "libsqstdlib.dll": "d0df0eb90b9540fd952849d5ff00091e53c40c70b9db126c00a40c2a417e415b",
}
SUPPORT_DLLS = {
    "libgcc_s_seh-1.dll": "43ba5455338bbeef8b1a70972aa54b2cac970fccbf98a1489b9ff322ac3ff822",
    "libstdc++-6.dll": "7a2b9bfc20dcd0eaa76dcae4a8d80c9bf069e64b3e053d34caaf657aa1927d82",
    "libwinpthread-1.dll": "ab59f9c2d2d9aabf33609e96ee386398cab26c747f577d8cac0c62713c4a0781",
}
CORE_SOURCE_SHA = "0140a5a2fbe18e4c7dab0df1a0a021523a037a276c69858505e662688d405c39"
BASE_SOURCE_SHA = "e0e23d72a70998a39b4c3596b72cd6d8e6894ef011c08d2f2e25de86398350dd"
CORE_MEMBER = "scripts/entity/world/camp/buildings/repair_building.nut"
CASE_NAMES = ["enabled_stock_root_const", "enabled_unknown_string",
              "enabled_unknown_object", "disabled_stock_no_root_const"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Not a regular source file: {path}")
    raw = path.read_bytes()
    if sha(raw) != expected:
        raise ValueError(f"SHA256 mismatch: {path}")
    return raw


def run(args):
    root = Path(__file__).resolve().parent
    harness = root / "tests/repair_const.nut"
    vm = args.vm.resolve(strict=True)
    support = args.support.resolve(strict=True)
    pinned(vm, VM_SHA)
    for name, fingerprint in VM_DLLS.items():
        pinned(vm.parent / name, fingerprint)
    for name, fingerprint in SUPPORT_DLLS.items():
        pinned(support / name, fingerprint)
    baseline = pinned(root / "inputs/equipment_work-027.nut", BASE_SOURCE_SHA)
    replacement = b"local color = ::Const.UI.Color.PositiveEventValue;"
    old = b"local color = building.Const.UI.Color.PositiveEventValue;"
    if baseline.count(old) != 1:
        raise ValueError("Expected exactly one root-lookup replacement")
    expected_source = baseline if args.phase == "red" else baseline.replace(old, replacement, 1)
    source = pinned(args.source, sha(expected_source))
    core = pinned(args.core_source, CORE_SOURCE_SHA)
    normalized = core.decode("utf-8").replace("\r\n", "\n")
    matches = re.findall(r"\tfunction getDescription\(\)\n\t\{(.*?)\n\t\}", normalized, re.S)
    if len(matches) != 1 or matches[0].count("return desc;") != 1:
        raise ValueError("Cannot extract the one pinned core description function")
    core_function = ("return function()\n{" + matches[0] + "\n}\n").encode("utf-8")
    if args.output_dir.exists() or args.output_dir.is_symlink():
        raise ValueError("Output directory must be new")
    args.output_dir.mkdir()
    core_fixture = args.output_dir / "core_description.nut"
    core_fixture.write_bytes(core_function)
    env = dict(os.environ)
    env["PATH"] = str(support) + os.pathsep + env.get("PATH", "")
    command = [str(vm), str(harness), str(args.source.resolve()), str(core_fixture.resolve())]
    result = subprocess.run(command, cwd=root, env=env, encoding="utf-8",
                            capture_output=True, timeout=20, check=False)
    (args.output_dir / "stdout.txt").write_bytes(result.stdout.encode("utf-8"))
    (args.output_dir / "stderr.txt").write_bytes(result.stderr.encode("utf-8"))
    cases = []
    for line in result.stdout.splitlines():
        if line.startswith("CASE|"):
            parts = line.split("|", 3)
            if len(parts) != 4:
                raise ValueError("Malformed VM case output")
            cases.append({"name": parts[1], "status": parts[2], "detail": parts[3]})
    counts = re.search(r"^LEGENDS028_REPAIR_CONST passed=(\d+) failed=(\d+)$",
                       result.stdout, re.M)
    expected_statuses = ["FAIL", "FAIL", "FAIL", "PASS"] if args.phase == "red" else ["PASS"] * 4
    observed_statuses = [case["status"] for case in cases]
    error_headers = re.findall(r"^AN ERROR HAS OCCURRED \[(.*?)\]$", result.stderr, re.M)
    expected_counts = (1, 3) if args.phase == "red" else (4, 0)
    expectations = (result.returncode == 0 and counts is not None
                    and [case["name"] for case in cases] == CASE_NAMES
                    and observed_statuses == expected_statuses
                    and tuple(map(int, counts.groups())) == expected_counts)
    if args.phase == "red":
        expectations = expectations and all("the index 'Const' does not exist" in case["detail"]
                                            for case in cases[:3])
        # This VM prints caught script errors as well as returning the exception.
        expectations = (expectations
                        and error_headers == ["the index 'Const' does not exist"] * 3
                        and result.stderr.count("*FUNCTION [repairDescription()]") == 3
                        and result.stderr.count("line [11]") == 3)
    else:
        expectations = expectations and not result.stderr
    evidence = {
        "schema": 1, "round": 486, "candidate": "Legends028", "version": "0.1.27",
        "phase": args.phase, "test_type": "isolated Squirrel 3.2 VM regression",
        "native_game_verified": False, "full_modern_hooks_runtime": False,
        "scope": "repair getDescription; missing building.Const and root Const; unknown/disabled branches",
        "checker_sha256": sha(Path(__file__).read_bytes()),
        "harness_sha256": sha(harness.read_bytes()), "adapter_sha256": sha(source),
        "core_member": CORE_MEMBER, "core_source_sha256": sha(core),
        "core_function_sha256": sha(core_function),
        "vm_sha256": VM_SHA, "vm_dll_sha256": VM_DLLS, "support_dll_sha256": SUPPORT_DLLS,
        "command": command, "python": sys.version, "platform": sys.platform,
        "exit_code": result.returncode, "stderr_bytes": len(result.stderr.encode("utf-8")),
        "vm_script_error_headers": error_headers,
        "cases": cases, "passed": int(counts[1]) if counts else None,
        "failed": int(counts[2]) if counts else None,
        "expected_red_observed" if args.phase == "red" else "green_pass": bool(expectations),
        "stdout_sha256": sha(result.stdout.encode("utf-8")),
        "stderr_sha256": sha(result.stderr.encode("utf-8")),
        "installed_anything": False, "game_started": False,
    }
    (args.output_dir / "receipt.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")
    print(json.dumps({"phase": args.phase, "passed": evidence["passed"], "failed": evidence["failed"],
                      "expectations_met": bool(expectations), "receipt": str(args.output_dir / "receipt.json")},
                     ensure_ascii=False))
    return 0 if expectations else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, choices=("red", "green"))
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--core-source", type=Path, required=True)
    parser.add_argument("--vm", type=Path, required=True)
    parser.add_argument("--support", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        raise SystemExit(run(args))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
