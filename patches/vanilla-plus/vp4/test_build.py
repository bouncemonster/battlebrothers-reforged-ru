"""Checks the release boundary using disposable archives, never a game profile."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from build import build_pack


class PackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.inputs = self.root / "inputs"
        self.inputs.mkdir()
        self.output = self.root / "vp3.zip"
        self.manifest = self.root / "manifest.json"
        self.add_archive("content.zip", {"scripts/content.nut": b"return 1;"})
        self.spec = {"schema": 1, "profile": "VP4", "base": "Original 471",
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


if __name__ == "__main__":
    unittest.main()
