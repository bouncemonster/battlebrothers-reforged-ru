"""Run pinned VP3 + VP4 scripts in standalone Squirrel 3.0.7.

All outputs are retained under this directory. This is a bounded service harness,
not Battle Brothers, a native-game test, a save compatibility test or a deployment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SCRIPT_ROOTS = {"scripts", "msu", "modern_hooks", "stdlib", "rosetta", "hackflows",
                "camps_and_artifacts", "background_perks", "hackflows_perks", "retinue_ups"}
DEFAULT_SCENARIOS = ("no-modern", "no-legacy", "no-msu", "stdlib-floor", "paired")
SCENARIOS = DEFAULT_SCENARIOS + ("fix-baseline", "fix-ru", "fix-existing-ru", "fix-other-lang", "fix-no-rosetta", "fix-version-guard")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verified_inputs(overlays: list[Path], overlay_shas: list[str], inputs_dir: Path | None = None) -> list[dict]:
    lock = json.loads((ROOT / "inputs.json").read_text())
    entries = [dict(x) for x in lock["components"]]
    if inputs_dir is not None:
        directory = inputs_dir.resolve(strict=True)
        if not directory.is_dir():
            raise ValueError("--inputs-dir must be a directory")
        for entry in entries:
            entry["default_path"] = entry["path"]
            entry["path"] = str(directory / entry["file"])
    if len(overlays) != len(overlay_shas):
        raise ValueError("Each --overlay-zip requires a corresponding --overlay-sha256, in the same order")
    for index, (overlay, overlay_sha) in enumerate(zip(overlays, overlay_shas)):
        if re.fullmatch(r"[a-fA-F0-9]{64}", overlay_sha) is None:
            raise ValueError("An overlay requires its explicit 64-hex --overlay-sha256")
        entries.append({"component": f"overlay-{index}", "path": str(overlay.resolve(strict=True)),
                        "file": overlay.name, "sha256": overlay_sha.lower(), "role": "local_overlay"})
    for entry in entries:
        source = (ROOT / entry["path"]).resolve(strict=True)
        if not source.is_file() or source.suffix.lower() != ".zip":
            raise ValueError(f"Not an archive: {source}")
        actual = sha(source.read_bytes())
        if actual != entry["sha256"]:
            raise ValueError(f"Pinned hash mismatch for {entry['component']}: {actual}")
        entry["absolute_path"] = str(source)
    return entries


def collect(entries: list[dict], workspace: Path) -> tuple[dict, dict, list[str]]:
    hashes, origins, overlays = {}, {}, []
    vfs = workspace / "vfs"
    for entry in entries:
        component = entry["component"]
        with ZipFile(entry["absolute_path"]) as archive:
            for info in archive.infolist():
                raw = info.filename
                name = PurePosixPath(raw)
                if name.is_absolute() or ".." in name.parts or "\\" in raw:
                    raise ValueError(f"Unexpected member path {raw!r}")
                if info.is_dir() or not name.parts or name.suffix != ".nut":
                    continue
                if name.parts[0] not in SCRIPT_ROOTS:
                    raise ValueError(f"Undeclared Squirrel root: {raw}")
                relative = name.as_posix()
                if relative in hashes:
                    raise ValueError(f"Duplicate script: {relative} from {origins[relative]} and {component}")
                data = archive.read(info)
                target = vfs.joinpath(*name.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                hashes[relative] = sha(data)
                origins[relative] = component
                if component.startswith("overlay-") and relative.startswith("scripts/!mods_preload/"):
                    overlays.append(relative[:-4])
    index = sorted(k[:-4] for k in hashes)
    (workspace / "index.nut").write_text("return " + json.dumps(index) + ";\n", encoding="utf-8")
    (workspace / "overlay_preloads.nut").write_text("return " + json.dumps(sorted(overlays)) + ";\n", encoding="utf-8")
    troops = set()
    for path in (vfs / "camps_and_artifacts/config").glob("spawnlist*.nut"):
        troops.update(re.findall(r"World\.Spawn\.Troops\.(\w+)", path.read_text(encoding="utf-8-sig")))
    (workspace / "troops.nut").write_text("return " + json.dumps(sorted(troops)) + ";\n", encoding="utf-8")
    return hashes, origins, overlays


def corpus_fixture(work: Path, entries: list[dict], baseline_report: Path | None, corpus_override: Path | None = None) -> dict:
    lock = json.loads((ROOT / "inputs.json").read_text())["localization_corpus"]
    source = (corpus_override if corpus_override is not None else ROOT / lock["path"]).resolve(strict=True)
    raw = source.read_bytes()
    if sha(raw) != lock["sha256"]:
        raise ValueError("Pinned localization corpus changed")
    cases = json.loads(raw)
    if len(cases) != lock["case_count"] or len({x["id"] for x in cases}) != len(cases):
        raise ValueError("Unexpected or duplicate localization cases")
    (work / "xbe_cases.nut").write_text("return " + json.dumps(cases, ensure_ascii=False) + ";\n", encoding="utf-8")
    comparison = []
    context = {"corpus": lock, "corpus_actual_path": str(source), "baseline_report": None}
    xbe_present = any(x["file"] == "mod_bbru_xbe_ru_1.0.0.zip" for x in entries)
    if xbe_present and baseline_report is None:
        raise ValueError("The XBE overlay requires --baseline-report for the foreign-pattern comparison")
    if baseline_report is not None:
        report = baseline_report.resolve(strict=True)
        data = json.loads(report.read_bytes())
        prior = data["scenarios"]["paired"]
        if not prior["checks_pass"]:
            raise ValueError("The baseline paired behavior checks did not pass")
        current_inputs = {x["file"]: x["sha256"] for x in entries}
        previous_inputs = {x["file"]: x["sha256"] for x in data["inputs"]}
        if any(current_inputs.get(name) != digest for name, digest in previous_inputs.items()):
            raise ValueError("Baseline archive identities differ from this run")
        if set(current_inputs) - set(previous_inputs) != {"mod_bbru_xbe_ru_1.0.0.zip"}:
            raise ValueError("Baseline must differ by the XBE RU archive alone")
        samples = prior["foreign_pattern_samples"]
        if len(samples) != 4:
            raise ValueError("Baseline must contain exactly four recorded foreign-pattern samples")
        comparison = [{"input": text, "before": actual} for text, actual in samples.items()]
        context["baseline_report"] = {"path": str(report), "sha256": sha(report.read_bytes()),
                                       "input_count": len(previous_inputs), "samples": samples}
    (work / "xbe_baseline.nut").write_text("return " + json.dumps(comparison, ensure_ascii=False) + ";\n", encoding="utf-8")
    return context


def classify_stderr(mode: str, stderr: bytes) -> tuple[bool, list[str]]:
    """Only the two intentionally caught loader failures may emit VM diagnostics."""
    if not stderr:
        return True, []
    messages = re.findall(r"AN ERROR HAS OCCURED \[([^\n]*)\]", stderr.decode("utf-8", "replace"))
    expected = {
        "no-modern": ("Mod mod_camps_and_artifacts is not using a numeric version. Mods must use nonnegative numeric versions.", 1),
        "no-legacy": ("the index 'mods_hookExactClass' does not exist", 2),
    }
    if mode not in expected:
        return False, messages
    message, count = expected[mode]
    return len(messages) == count and all(value == message for value in messages), messages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sq", type=Path, default=ROOT.parent / "toolchain/bin/squirrel")
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--scenario", choices=SCENARIOS, action="append")
    parser.add_argument("--overlay-zip", type=Path, action="append", default=[])
    parser.add_argument("--overlay-sha256", action="append", default=[])
    parser.add_argument("--baseline-report", type=Path)
    parser.add_argument("--inputs-dir", type=Path, help="Resolve the thirteen pinned archives by filename in this directory")
    parser.add_argument("--corpus", type=Path, help="Resolve the private 65-case corpus here, retaining its pinned SHA-256")
    args = parser.parse_args()
    if re.fullmatch(r"[a-z][a-z0-9_-]*", args.run_name) is None:
        parser.error("--run-name must contain only lowercase letters, digits, '_' or '-'")
    entries = verified_inputs(args.overlay_zip, args.overlay_sha256, args.inputs_dir)
    binary = args.sq.resolve(strict=True)
    work = ROOT / "runs" / args.run_name
    work.mkdir(parents=True, exist_ok=False)
    own_hashes = {}
    for name in ("harness.nut", "checks_vp4.nut", "checks_curse.nut", "checks_xbe.nut"):
        source = ROOT / name
        shutil.copyfile(source, work / name)
        own_hashes[name] = sha(source.read_bytes())
    hashes, origins, overlays = collect(entries, work)
    corpus = corpus_fixture(work, entries, args.baseline_report, args.corpus)
    env = dict(os.environ, TZ="UTC", LC_ALL="C.UTF-8", PYTHONDONTWRITEBYTECODE="1")
    version = subprocess.run([str(binary), "-v"], capture_output=True, timeout=10, cwd=work, env=env)
    receipt = {
        "schema": 2, "scope": "standalone Squirrel, synthetic game boundaries, bounded real MSU service slice",
        "native_verified": False, "installed": False, "full_campaign_verified": False,
        "ui_verified": False, "save_compatibility_verified": False, "vendor_modified": False,
        "sq_sha256": sha(binary.read_bytes()), "sq_version": (version.stdout + version.stderr).decode("utf-8", "replace").strip(),
        "harness_sha256": own_hashes, "runner_sha256": sha(Path(__file__).read_bytes()),
        "input_lock_sha256": sha((ROOT / "inputs.json").read_bytes()), "inputs": entries,
        "collected_members": {key: {"component": origins[key], "sha256": hashes[key]} for key in sorted(hashes)},
        "overlay_preloads": overlays, "localization_contract": corpus, "scenarios": {},
        "synthetic_boundaries": [
            "GameInfo, Time, Math random draws and game Const enum/fixture data",
            "IO script discovery/include and registered synthetic BB class prototypes",
            "World/Tactical actor, roster, flags, money, party and location fixture services",
            "UI popup, JS/CSS registration endpoints and log sinks",
            "MSU unrelated add-ons exposed only as registerMod sinks; full msu/load not executed",
        ],
    }
    selected = args.scenario or list(DEFAULT_SCENARIOS)
    for mode in selected:
        command = [str(binary), "-d", "harness.nut", mode]
        try:
            result = subprocess.run(command, cwd=work, capture_output=True, timeout=60, env=env)
            stdout, stderr, exit_code, timed_out = result.stdout, result.stderr, result.returncode, False
        except subprocess.TimeoutExpired as error:
            stdout, stderr, exit_code, timed_out = error.stdout or b"", error.stderr or b"", None, True
        (work / f"{mode}.stdout.log").write_bytes(stdout)
        (work / f"{mode}.stderr.log").write_bytes(stderr)
        text = stdout.decode("utf-8", "replace")
        lines = text.splitlines()
        used = sorted(set(line[5:] for line in lines if line.startswith("READ ")))
        checks = [line[5:] for line in lines if line.startswith("PASS ")]
        stderr_expected, stderr_messages = classify_stderr(mode, stderr)
        stats = {
            "command": command, "exit_code": exit_code, "timeout": timed_out,
            "checks_pass": exit_code == 0 and stderr_expected and f"SUITE PASS {mode}" in lines and "SUITE FAIL" not in text,
            "stderr_classification": "empty" if not stderr else "expected_caught_dependency_error" if stderr_expected else "unexpected",
            "stderr_exception_messages": stderr_messages,
            "checks": checks, "errors": [line[6:] for line in lines if line.startswith("ERROR ")],
            "warnings": [line[5:] for line in lines if line.startswith("WARN ")],
            "findings": [line[8:] for line in lines if line.startswith("FINDING ")],
            "foreign_pattern_samples": {line.split("\t", 2)[1]: line.split("\t", 2)[2]
                                        for line in lines if line.startswith("PATTERN SAMPLE\t")},
            "curse_observations": [line[13:] for line in lines if line.startswith("CURSE COUNTS ")],
            "dependency_records": [line.split("\t")[1:] for line in lines if line.startswith("DEPENDENCY\t")],
            "registry_records": [line.split("\t")[1:] for line in lines if line.startswith("REGISTRY\t")],
            "xbe_corpus_cases": [line[16:] for line in lines if line.startswith("XBE CORPUS CASE\t")],
            "xbe_baseline_comparison": [{"input": fields[1], "before": fields[2], "after": fields[3]}
                                        for fields in (line.split("\t", 3) for line in lines if line.startswith("XBE BASELINE\t"))],
            "xbe_install_observations": [line.split("\t")[1:] for line in lines if line.startswith("XBE INSTALL\t")],
            "tail_pattern_observations": [line.split("\t")[1:] for line in lines if line.startswith("TAIL PATTERN\t")],
            "executed_members": {key: {"component": origins[key], "sha256": hashes[key]} for key in used},
            "executed_member_count": len(used), "stdout_sha256": sha(stdout), "stderr_sha256": sha(stderr),
        }
        receipt["scenarios"][mode] = stats
        print(mode, "CHECKS PASS" if stats["checks_pass"] else "CHECKS FAIL", len(checks), "checks", len(used), "vendor members")
        if not stats["checks_pass"]:
            print(text[-2500:])
            print(stderr.decode("utf-8", "replace")[-3000:])
        receipt["harness_checks_pass"] = all(x["checks_pass"] for x in receipt["scenarios"].values())
        receipt["compatibility_certified"] = False
        (work / "results.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Receipt:", work / "results.json")
    return 0 if receipt["harness_checks_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
