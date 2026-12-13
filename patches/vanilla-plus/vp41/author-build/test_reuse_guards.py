#!/usr/bin/env python3
"""Narrow checks for source-cache, binary-cache and payload substitution risks."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import audit_candidates as audit
import prepare_sources as prepare

ROOT = Path(__file__).resolve().parent


class ReuseGuards(unittest.TestCase):
    def test_exact_cache_is_accepted(self):
        result = prepare.verify_squirrel_source(ROOT / "toolchain/squirrel_3_0_7_stable.tar.gz", ROOT / "toolchain/squirrel-3.0.7")
        self.assertEqual(result["files"], 80)
        prepare.verify_squirrel_binary(ROOT / "toolchain/squirrel-3.0.7/SQUIRREL3/bin/sq")

    def test_changed_source_copy_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="source-guard-", dir=ROOT / "work") as temporary:
            copied = Path(temporary) / "source"
            shutil.copytree(ROOT / "toolchain/squirrel-3.0.7", copied)
            changed = copied / "SQUIRREL3/include/squirrel.h"
            changed.write_bytes(changed.read_bytes() + b"\n// changed cache\n")
            with self.assertRaisesRegex(RuntimeError, "source bytes differ"):
                prepare.verify_squirrel_source(ROOT / "toolchain/squirrel_3_0_7_stable.tar.gz", copied)

    def test_changed_binary_copy_is_rejected_before_execution(self):
        with tempfile.TemporaryDirectory(prefix="binary-guard-", dir=ROOT / "work") as temporary:
            copied = Path(temporary) / "sq"
            copied.write_bytes((ROOT / "toolchain/squirrel-3.0.7/SQUIRREL3/bin/sq").read_bytes() + b"changed")
            with self.assertRaisesRegex(RuntimeError, "Unverified Squirrel binary blocked"):
                prepare.verify_squirrel_binary(copied)

    def test_exact_members_and_same_count_substitution(self):
        repo = ROOT / "source/druid"
        commit = audit.EXPECTED["druid"]["commit"]
        actual = set(audit.members(ROOT / "dist/mod_druid_0.5.2.zip"))
        audit.verify_member_names(actual, repo, "druid", commit)
        replaced = actual - {"scripts/config/z_druid.nut"} | {"README.md"}
        self.assertEqual(len(replaced), len(actual))
        with self.assertRaisesRegex(RuntimeError, "Payload member set differs"):
            audit.verify_member_names(replaced, repo, "druid", commit)


if __name__ == "__main__":
    unittest.main(verbosity=2)
