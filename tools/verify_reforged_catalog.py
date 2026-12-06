#!/usr/bin/env python3
"""Check declared Reforged catalog metadata offline; never modify files."""

import argparse
import json
from pathlib import Path


def verify(root: Path) -> list[str]:
    catalog = json.loads((root / "site/product_catalog.json").read_text(encoding="utf-8"))
    status = json.loads((root / "site/status.json").read_text(encoding="utf-8"))
    product = catalog["products"]["reforged"]
    current = product["private_candidate"]
    coverage = product["coverage"]
    public = product["publication"]["public_release"]
    beta = status["public_beta"]
    errors = []

    def equal(label: str, actual, expected) -> None:
        if actual != expected:
            errors.append(f"{label}: {actual!r} != {expected!r}")

    equal("catalog/site revision", catalog["site_revision"], status["revision"])
    equal("status/site-update revision", status["site_update"]["revision"], status["revision"])
    equal("current candidate", current, status["reforged"]["private_candidate"])
    equal("coverage revision", coverage.get("private_candidate_revision"), current["revision"])
    equal("coverage dictionary pairs", coverage["private_dictionary_pairs"], current["dictionary_pairs"])
    if "private_source_bindings" in coverage:
        if "source_bindings" not in current:
            errors.append("coverage source bindings have no current-candidate evidence")
        else:
            equal("coverage source bindings", coverage["private_source_bindings"], current["source_bindings"])

    historical = product["historical_private_candidate_364"]
    historical_status = status["history"]["status_364_private_candidates"]["reforged"]
    for field in ("revision", "dictionary_pairs", "source_bindings"):
        equal(f"historical candidate {field}", historical[field], historical_status[field])

    for field in ("version", "sha256", "bytes"):
        equal(f"public beta {field}", public[field], beta[field])
    equal("public beta path", public["download_url"], beta["path"])
    equal("public version", status["reforged"]["public_version"], beta["version"])
    equal("public download", status["reforged"]["public_download"], beta["path"])

    checksum_rows = []
    for row in (root / "site/releases/SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if row.strip():
            digest, filename = row.split(maxsplit=1)
            if filename.lstrip("*") == public["download_url"].lstrip("/"):
                checksum_rows.append(digest)
    equal("public checksum declaration", checksum_rows, [public["sha256"]])
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        errors = verify(args.root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"ERROR: unreadable or invalid catalog input: {error}")
        return 2
    if errors:
        print("FAIL: declared Reforged metadata is inconsistent")
        for error in errors:
            print(f"- {error}")
        return 1
    print("PASS: declared Reforged catalog, status and checksum metadata agree")
    print("Scope: metadata only; archive bytes, game compatibility and translation completeness were not checked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
