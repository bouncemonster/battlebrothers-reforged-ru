"""Run a bounded VP3 script integration in standalone Squirrel 3.0.7.

Use each component's exact ZIP or tag checkout. Writes one JSON receipt; no
game, device or network access. The harness must be next to this file.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile


ROOTS = {"scripts", "msu", "modern_hooks", "stdlib", "rosetta", "hackflows", "camps_and_artifacts", "background_perks", "hackflows_perks"}
COMPONENTS = ["modern", "msu", "rosetta", "stdlib", "legacy", "camps", "xbe", "ice", "background", "hackperks"]
SCENARIOS = ["no-modern", "no-legacy", "no-msu", "paired"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_scripts(source):
    if source.is_file():
        with ZipFile(source) as archive:
            for info in archive.infolist():
                yield info.filename, lambda entry=info: archive.read(entry)
    else:
        for path in source.rglob("*.nut"):
            yield path.relative_to(source).as_posix(), path.read_bytes


def collect(inputs, workspace):
    files, origins, input_meta = {}, {}, {}
    vfs = workspace / "vfs"
    for component, source in inputs.items():
        input_meta[component] = {
            "name": source.name,
            "basis": "archive" if source.is_file() else "source_directory",
            "sha256": sha(source.read_bytes()) if source.is_file() else None,
        }
        for raw, read in source_scripts(source):
            name = PurePosixPath(raw)
            if not name.parts or name.parts[0] not in ROOTS or name.suffix != ".nut":
                continue
            if name.is_absolute() or ".." in name.parts or "\\" in raw:
                raise ValueError(f"Unexpected script path {raw!r}")
            relative = name.as_posix()
            if relative in files:
                raise ValueError(f"Script supplied twice: {relative} by {origins[relative]} and {component}")
            data = read()
            target = vfs / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            files[relative] = sha(data)
            origins[relative] = component
    index = sorted(k[:-4] for k in files)
    (workspace/"index.nut").write_text("return " + json.dumps(index) + ";\n", encoding="utf-8")
    troop_names = set()
    for path in (vfs/"camps_and_artifacts/config").glob("spawnlist*.nut"):
        troop_names.update(re.findall(r"World\.Spawn\.Troops\.(\w+)", path.read_text(encoding="utf-8-sig")))
    (workspace/"troops.nut").write_text("return " + json.dumps(sorted(troop_names)) + ";\n", encoding="utf-8")
    return files, origins, input_meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sq", type=Path, required=True)
    for name in COMPONENTS:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    binary = args.sq.resolve(strict=True)
    inputs = {name: getattr(args, name).resolve(strict=True) for name in COMPONENTS}
    harness = Path(__file__).with_name("harness.nut")
    with tempfile.TemporaryDirectory(prefix="vp3-vm-") as workdir:
        temp = Path(workdir)
        shutil.copyfile(harness, temp / "harness.nut")
        hashes, origins, input_meta = collect(inputs, temp)
        receipt = {"schema": 1, "scope":"standalone Squirrel, synthetic game boundaries, partial MSU services, no UI/save/game runtime",
                   "sq_sha256":sha(binary.read_bytes()),"harness_sha256":sha(harness.read_bytes()),"inputs":input_meta,"scenarios":{}}
        version = subprocess.run([str(binary),"-v"], capture_output=True,timeout=10)
        receipt["sq_version"]=(version.stdout+version.stderr).decode("utf-8","replace").strip()
        for mode in SCENARIOS:
            result = subprocess.run([str(binary), "-d", "harness.nut", mode], cwd=temp, capture_output=True, timeout=60)
            output=result.stdout.decode("utf-8", "replace")
            stats = {"exit":result.returncode,
                     "pass":result.returncode==0 and f"SUITE PASS {mode}" in output.splitlines() and "SUITE FAIL" not in output,
                     "checks":[s[5:] for s in output.splitlines() if s.startswith("PASS ")],
                     "errors":[s[6:] for s in output.splitlines() if s.startswith("ERROR ")],
                     "warnings":[s[5:] for s in output.splitlines() if s.startswith("WARN ")]}
            receipt["scenarios"][mode]=stats
            if not stats["pass"]:
                print(output[-8000:])
                print(result.stderr.decode("utf-8","replace")[-2000:])
            else:
                print(mode, "PASS", len(stats["checks"]), "checks")
            if mode=="paired":
                used = sorted(set(s[5:] for s in output.splitlines() if s.startswith("READ ")))
                receipt["executed_members"]={component:{key:hashes[key] for key in used if origins[key]==component} for component in inputs}
                receipt["executed_member_count"]=len(used)
        receipt["pass"]=all(s["pass"] for s in receipt["scenarios"].values())
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return 0 if receipt["pass"] else 1


if __name__=="__main__":
    raise SystemExit(main())
