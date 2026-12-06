"""Reproduce the unmodified Standout 1.4.1 checkResist defect; no game engine."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    manifest = json.loads((ROOT / "inputs.json").read_text())
    work = ROOT / "actor-probe"
    work.mkdir(exist_ok=True)
    inputs = {}
    for component, member, output in [
        ("standout", "scripts/skills/cursed_effect.nut", "cursed_effect.nut"),
        ("stdlib", "stdlib/rand.nut", "stdlib_rand.nut"),
    ]:
        entry = next(x for x in manifest["components"] if x["component"] == component)
        archive = (ROOT / entry["path"]).resolve(strict=True)
        if sha(archive.read_bytes()) != entry["sha256"]:
            raise RuntimeError(f"Pinned input hash mismatch: {component}")
        with ZipFile(archive) as source:
            data = source.read(member)
        (work / output).write_bytes(data)
        inputs[component] = {"archive": str(archive), "archive_sha256": entry["sha256"],
                             "member": member, "member_sha256": sha(data)}
    probe = ROOT / "actor_probe.nut"
    shutil.copyfile(probe, work / "actor_probe.nut")
    binary = ROOT.parent / "toolchain/bin/squirrel"
    command = [str(binary), "-d", "actor_probe.nut"]
    result = subprocess.run(command, cwd=work, capture_output=True, timeout=15)
    (work / "stdout.log").write_bytes(result.stdout)
    (work / "stderr.log").write_bytes(result.stderr)
    text = result.stdout.decode("utf-8", "replace")
    cases = []
    for line in text.splitlines():
        if line.startswith("CASE\t"):
            _, name, outcome, error, rng, properties, hidden, logs = line.split("\t")
            cases.append({"name": name, "observation_expected": outcome == "EXPECTED", "error": error,
                          "rng_calls": int(rng), "property_reads": int(properties),
                          "hidden_checks": int(hidden), "log_calls": int(logs)})
    reproduced = (result.returncode == 0 and not result.stderr and len(cases) == 4
                  and all(x["observation_expected"] for x in cases)
                  and "PROBE EXPECTED DEFECT REPRODUCED" in text.splitlines())
    receipt = {"schema": 1, "scope": "narrow standalone Squirrel source probe, synthetic actor/container/log/RNG boundaries",
               "native_verified": False, "vendor_modified": False, "defect_reproduced": reproduced,
               "compatibility_pass": False, "command": command, "exit_code": result.returncode,
               "sq_sha256": sha(binary.read_bytes()), "probe_sha256": sha(probe.read_bytes()),
               "inputs": inputs, "cases": cases}
    (work / "results.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    print(text)
    if result.stderr:
        print(result.stderr.decode("utf-8", "replace"))
    return 0 if reproduced else 1


if __name__ == "__main__":
    raise SystemExit(main())
