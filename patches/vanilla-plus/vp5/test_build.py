"""Bounded recipe/release checks; no game profile is installed or modified."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile


HERE = Path(__file__).resolve().parent
UPSTREAM_SHA = "de49aed889f489170ee5d1eb0fddec8091a1fa979fb1284c4a2a89d479dd0358"
DELTA_SHA = "bbb8c876c175339bd95f34ee3c71ebb58a9c6b67412e13acd98d174e410102d0"


def sha(body):
    return hashlib.sha256(body).hexdigest()


def pins(members):
    return {name: {"bytes": len(body), "sha256": sha(body)} for name, body in members.items()}


def fixture():
    original = {"scripts/a.nut": b'return "Old";\r\n',
                "ui/mods/const/text.js": b"Text = {};\r\n"}
    expected = {**original, "scripts/a.nut": b'return "New";\r\n',
                "ui/mods/const/text_ru.js": b"Text = {};\r\nText.ru = true;\n"}
    patches = [
        {"path": "scripts/a.nut", "source_path": "scripts/a.nut",
         "edits": [{"offset": 8, "delete_bytes": 3, "removed_sha256": sha(b"Old"),
                    "insert_utf8": "New"}]},
        {"path": "ui/mods/const/text_ru.js", "source_path": "ui/mods/const/text.js",
         "edits": [{"offset": 12, "delete_bytes": 0, "removed_sha256": sha(b""),
                    "insert_utf8": "Text.ru = true;\n"}]},
    ]
    for row in patches:
        row["source_sha256"] = sha(original[row["source_path"]])
        row["sha256"] = sha(expected[row["path"]])
        row["bytes"] = len(expected[row["path"]])
    recipe = {"schema": 1, "source_members": pins(original),
              "output_members": pins(expected), "patches": patches,
              "counts": {"source_members": 2, "changed_members": 2,
                         "replaced_members": 1, "added_members": 1,
                         "unchanged_members": 1, "effective_members": 3}}
    return original, expected, recipe


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue((HERE / "build.py").is_file(), "VP5 builder is not implemented")
        spec = importlib.util.spec_from_file_location("vp5_builder_under_test", HERE / "build.py")
        self.builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.builder)

    def test_exact_byte_edits_and_copy_source_preserve_originals(self):
        original, expected, recipe = fixture()
        before = dict(original)
        effective, changed = self.builder.patch_members(original, recipe)
        self.assertEqual(effective, expected)
        self.assertEqual(original, before)
        self.assertEqual(set(changed), {"scripts/a.nut", "ui/mods/const/text_ru.js"})

    def test_wrong_source_and_wrong_target_pins_fail(self):
        original, _, recipe = fixture()
        original["scripts/a.nut"] += b"unexpected"
        with self.assertRaisesRegex(ValueError, "SHA-256|member pin"):
            self.builder.patch_members(original, recipe)
        original, _, recipe = fixture()
        recipe["patches"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256|member pin"):
            self.builder.patch_members(original, recipe)

    def test_unsafe_or_case_alias_paths_fail(self):
        for field, value in (("path", "../outside.nut"), ("path", "scripts//a.nut"),
                             ("source_path", "../a.nut"),
                             ("path", "Scripts/a.nut")):
            with self.subTest(field=field, value=value):
                original, _, recipe = fixture()
                recipe["patches"][0][field] = value
                with self.assertRaisesRegex(ValueError, "Unsafe|case|member"):
                    self.builder.patch_members(original, recipe)

    def test_overlapping_out_of_bounds_and_wrong_removed_bytes_fail(self):
        for case in ("overlap", "bounds", "removed"):
            with self.subTest(case=case):
                original, _, recipe = fixture()
                edits = recipe["patches"][0]["edits"]
                if case == "overlap":
                    edits.append(dict(edits[0]))
                elif case == "bounds":
                    edits[0]["offset"] = 100
                else:
                    edits[0]["removed_sha256"] = "0" * 64
                with self.assertRaisesRegex(ValueError, "edit|SHA-256"):
                    self.builder.patch_members(original, recipe)

    def test_existing_output_is_preserved_before_reading_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "accepted.zip"
            output.write_bytes(b"previous accepted delivery")
            with self.assertRaises(FileExistsError):
                self.builder.build_pack(Path(temporary) / "missing", Path(temporary) / "missing.zip", output)
            self.assertEqual(output.read_bytes(), b"previous accepted delivery")


@unittest.skipUnless(os.environ.get("BBRU_STRONGHOLD_ZIP"),
                     "Set BBRU_STRONGHOLD_ZIP for exact private-release checks")
class ExactReleaseTests(unittest.TestCase):
    def setUp(self):
        RecipeTests.setUp(self)
        self.source = Path(os.environ["BBRU_STRONGHOLD_ZIP"])

    def test_recipe_reproduces_accepted_delta_twice_and_all_effective_bytes(self):
        self.assertEqual(sha(self.source.read_bytes()), UPSTREAM_SHA)
        first, first_receipt = self.builder.build_stronghold(self.source)
        second, second_receipt = self.builder.build_stronghold(self.source)
        self.assertEqual(first, second)
        self.assertEqual(first_receipt, second_receipt)
        self.assertEqual(first_receipt["delta_sha256"], DELTA_SHA)
        self.assertEqual(first_receipt["delta_bytes"], 65077)
        recipe = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))
        with zipfile.ZipFile(self.source) as archive:
            original = {name: archive.read(name) for name in archive.namelist()}
        effective, changed = self.builder.patch_members(original, recipe)
        self.assertEqual(sha(self.builder.zip_bytes(changed)), DELTA_SHA)
        expected_delta = os.environ.get("BBRU_STRONGHOLD_DELTA_ZIP")
        if expected_delta:
            self.assertEqual(self.builder.zip_bytes(changed), Path(expected_delta).read_bytes())
        with zipfile.ZipFile(io.BytesIO(first)) as archive:
            self.assertEqual({name: archive.read(name) for name in archive.namelist()}, effective)
            self.assertEqual(len(archive.namelist()), 187)
        self.assertEqual(sum(original[name] == effective[name] for name in original), 167)

    def test_changed_author_archive_fails_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            changed = Path(temporary) / "changed.zip"
            changed.write_bytes(self.source.read_bytes() + b"unexpected")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.builder.build_stronghold(changed)

    def test_wrong_vp4_hash_fails_without_final_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "mod_hooks.zip").write_bytes(b"unaccepted baseline")
            output = root / "vp5.zip"
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.builder.build_pack(root, self.source, output)
            self.assertFalse(output.exists())

    def test_full_pack_fixture_keeps_fifteen_archives_and_false_delivery_flags(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = json.loads((HERE.parent / "vp4/manifest.json").read_text(encoding="utf-8"))
            originals = {}
            for index, row in enumerate(manifest["files"]):
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w") as archive:
                    archive.writestr("scripts/fixture_%d.nut" % index, b"return;\n")
                originals[row["file"]] = data.getvalue()
                (root / row["file"]).write_bytes(data.getvalue())
                row["sha256"] = sha(data.getvalue())
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            recipe = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))
            recipe["vp4"]["manifest_sha256"] = sha(manifest_path.read_bytes())
            recipe_path = root / "recipe.json"
            recipe_path.write_text(json.dumps(recipe), encoding="utf-8")
            output = root / "first.zip"
            receipt = self.builder.build_pack(root, self.source, output, recipe_path, manifest_path)
            second = root / "second.zip"
            self.builder.build_pack(root, self.source, second, recipe_path, manifest_path)
            self.assertEqual(output.read_bytes(), second.read_bytes())
            self.assertEqual(receipt["gameplay_mod_count"], 8)
            self.assertEqual(len(receipt["files"]), 16)
            for flag in ("installed", "native_verified", "staged", "round_complete", "locale_complete"):
                self.assertFalse(receipt[flag])
            with zipfile.ZipFile(output) as archive:
                self.assertIsNone(archive.testzip())
                for name, raw in originals.items():
                    self.assertEqual(archive.read("mods/" + name), raw)
                profile = json.loads(archive.read("profile.json"))
                self.assertEqual(profile["profile"], "VP5")
                self.assertEqual(len(profile["files"]), 16)


if __name__ == "__main__":
    unittest.main()
