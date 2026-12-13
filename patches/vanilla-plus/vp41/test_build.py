"""Checks the release boundary using disposable archives, never a game profile."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from build import _build_pack as build_pack
from build import build_pack as build_profile, validate_profile_contract


class PackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.inputs = self.root / "inputs"
        self.inputs.mkdir()
        self.output = self.root / "vp41.zip"
        self.manifest = self.root / "manifest.json"
        self.add_archive("content.zip", {"scripts/content.nut": b"return 1;"})
        self.spec = {"schema": 1, "profile": "VP4.1", "base": "Original 471",
                     "files": [self.row("content.zip", "gameplay")]}
        self.save_spec()

    def add_archive(self, name, members):
        with zipfile.ZipFile(self.inputs / name, "w") as archive:
            for path, body in members.items():
                archive.writestr(path, body)

    def row(self, name, role):
        return {"file": name, "sha256": hashlib.sha256((self.inputs / name).read_bytes()).hexdigest(),
                "role": role, "source": "https://example.org/author/release", "version": "1.0"}

    def save_spec(self):
        self.manifest.write_text(json.dumps(self.spec), encoding="utf-8")

    def test_exact_inputs_make_repeatable_pack_and_do_not_claim_installation(self):
        receipt = build_pack(self.manifest, self.inputs, self.output)
        self.assertTrue(self.output.is_file(), "The accepted input must produce a pack")
        second = self.root / "second.zip"
        build_pack(self.manifest, self.inputs, second)
        self.assertEqual(self.output.read_bytes(), second.read_bytes())
        self.assertFalse(receipt["installed"])
        self.assertFalse(receipt["native_verified"])
        with zipfile.ZipFile(self.output) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.read("mods/content.zip"), (self.inputs / "content.zip").read_bytes())
            for name in ("druid-0.5.2-LICENSE.txt", "necro-0.5.2-LICENSE.txt"):
                self.assertEqual(archive.read("notices/" + name),
                                 (Path(__file__).parent / "author-build" / "notices" / name).read_bytes())

    def test_changed_input_is_rejected_before_output(self):
        with (self.inputs / "content.zip").open("ab") as target:
            target.write(b"unexpected bytes")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            build_pack(self.manifest, self.inputs, self.output)
        self.assertFalse(self.output.exists())

    def test_validly_hashed_zip_with_traversal_is_rejected(self):
        self.add_archive("content.zip", {"../outside.nut": b"return 1;"})
        self.spec["files"] = [self.row("content.zip", "gameplay")]
        self.save_spec()
        with self.assertRaisesRegex(ValueError, "Unsafe ZIP"):
            build_pack(self.manifest, self.inputs, self.output)
        self.assertFalse((self.root / "outside.nut").exists())
        self.assertFalse(self.output.exists())

    def test_different_members_at_same_game_path_are_rejected(self):
        self.add_archive("other.zip", {"scripts/content.nut": b"return 2;"})
        self.spec["files"].append(self.row("other.zip", "framework"))
        self.save_spec()
        with self.assertRaisesRegex(ValueError, "Conflicting member"):
            build_pack(self.manifest, self.inputs, self.output)
        self.assertFalse(self.output.exists())

    def test_input_name_cannot_escape_inputs_directory(self):
        self.spec["files"][0]["file"] = "../content.zip"
        self.save_spec()
        with self.assertRaisesRegex(ValueError, "Unsafe input"):
            build_pack(self.manifest, self.inputs, self.output)
        self.assertFalse(self.output.exists())

    def test_noncanonical_members_are_rejected_before_output(self):
        for index, path in enumerate(("scripts/./content.nut", "scripts//content.nut", "./scripts/content.nut", ".")):
            with self.subTest(path=path):
                output = self.root / ("invalid-%d.zip" % index)
                self.add_archive("content.zip", {path: b"return 1;"})
                self.spec["files"] = [self.row("content.zip", "gameplay")]
                self.save_spec()
                with self.assertRaisesRegex(ValueError, "Unsafe ZIP"):
                    build_pack(self.manifest, self.inputs, output)
                self.assertFalse(output.exists())

    def test_case_alias_between_archives_is_rejected(self):
        self.add_archive("other.zip", {"Scripts/content.nut": b"return 2;"})
        self.spec["files"].append(self.row("other.zip", "framework"))
        self.save_spec()
        with self.assertRaisesRegex(ValueError, "Conflicting member"):
            build_pack(self.manifest, self.inputs, self.output)
        self.assertFalse(self.output.exists())

    def test_case_alias_inside_archive_is_rejected(self):
        self.add_archive("content.zip", {"scripts/content.nut": b"return 1;", "Scripts/content.nut": b"return 2;"})
        self.spec["files"] = [self.row("content.zip", "gameplay")]
        self.save_spec()
        with self.assertRaisesRegex(ValueError, "Unsafe ZIP"):
            build_pack(self.manifest, self.inputs, self.output)
        self.assertFalse(self.output.exists())

    def test_existing_deliverable_is_preserved(self):
        self.output.write_bytes(b"previous accepted version")
        with self.assertRaises(FileExistsError):
            build_pack(self.manifest, self.inputs, self.output)
        self.assertEqual(self.output.read_bytes(), b"previous accepted version")


class ProfileContractTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(Path(__file__).with_name("manifest.json").read_text(encoding="utf-8"))

    def test_exact_published_eighteen_inputs_are_admitted(self):
        validate_profile_contract(self.spec)
        self.assertEqual(len(self.spec["files"]), 18)
        self.assertEqual(sum(r["role"] == "gameplay" for r in self.spec["files"]), 9)

    def test_incomplete_or_changed_profile_is_rejected_before_archive_access(self):
        cases = {}
        cases["missing"] = copy.deepcopy(self.spec); cases["missing"]["files"].pop()
        cases["duplicate"] = copy.deepcopy(self.spec); cases["duplicate"]["files"][-1] = cases["duplicate"]["files"][0]
        cases["wrong_hash"] = copy.deepcopy(self.spec); cases["wrong_hash"]["files"][0]["sha256"] = "0" * 64
        cases["wrong_role"] = copy.deepcopy(self.spec); cases["wrong_role"]["files"][0]["role"] = "gameplay"
        cases["extra"] = copy.deepcopy(self.spec); cases["extra"]["files"].append(copy.deepcopy(self.spec["files"][0]))
        cases["wrong_base"] = copy.deepcopy(self.spec); cases["wrong_base"]["base"] = "Unverified base"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); manifest = root / "manifest.json"; output = root / "vp41.zip"
            for name, spec in cases.items():
                with self.subTest(case=name):
                    manifest.write_text(json.dumps(spec), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "input contract mismatch"):
                        build_profile(manifest, root / "absent-inputs", output)
                    self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
