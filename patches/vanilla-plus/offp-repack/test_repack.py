"""Safety and exact-release checks for the OFF+ packaging-only operation."""

import hashlib
import importlib.util
import io
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile


HERE = Path(__file__).resolve().parent
SOURCE_SHA256 = "3d1df7a6bb7a84c37153b7299c381633ee53d5cf4e819e57764721b61659ba06"
SOURCE_BYTES = 2672922


def member(name, mode=0, flags=0, size=0, dos_attributes=0):
    info = zipfile.ZipInfo(name)
    info.external_attr = (mode << 16) | dos_attributes
    info.flag_bits = flags
    info.file_size = size
    return info


def zip_fixture(entries):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_STORED) as archive:
        for name, body in entries:
            archive.writestr(name, body)
    return stream.getvalue()


class RepackCase(unittest.TestCase):
    def setUp(self):
        self.assertTrue((HERE / "repack.py").is_file(), "OFF+ repacker is not implemented")
        spec = importlib.util.spec_from_file_location("offp_repack_under_test", HERE / "repack.py")
        self.repacker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.repacker)


class MemberValidationTests(RepackCase):
    def test_normalizes_separators_and_keeps_source_metadata_unchanged(self):
        infos = [member("scripts\\"), member("scripts\\a.cnut"), member("ui/mods/a.js")]
        before = [(item.filename, item.orig_filename, item.external_attr) for item in infos]
        result = self.repacker.validate_members(infos)
        self.assertEqual([name for _, name in result], ["scripts/", "scripts/a.cnut", "ui/mods/a.js"])
        self.assertEqual([item for item, _ in result], infos)
        self.assertEqual([(item.filename, item.orig_filename, item.external_attr) for item in infos], before)

    def test_rejects_traversal_absolute_and_noncanonical_names(self):
        names = ["", ".", "..", "./a", "../a", "a/../b", "a\\..\\b", "/a", "\\a",
                 "//host/share", "\\\\host\\share", "C:/a", "C:a", "a//b", "a\\\\b", "a/./b",
                 "a//", "a\\/b", "a\x00hidden", "a\nb", "a\x7fb", "a:b", "a?b", "a*b",
                 'a"b', "a<b", "a>b", "a|b", "a. ", "a./b", "a /b", "CON", "con.txt",
                 "dir/NUL.cnut", "COM1", "LPT9.txt"]
        for name in names:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.repacker.validate_members([member(name)])

    def test_rejects_duplicate_and_separator_collisions(self):
        for names in [("a", "a"), ("dir\\a", "dir/a"), ("dir\\", "dir/")]:
            with self.subTest(names=names):
                with self.assertRaises(ValueError):
                    self.repacker.validate_members([member(name) for name in names])

    def test_rejects_file_and_parent_directory_case_aliases(self):
        cases = [("a", "A"), ("scripts/a", "Scripts/b"), ("a/", "A/"),
                 ("a/B/file", "a/b/other"), ("Straße/a", "STRASSE/b")]
        for names in cases:
            with self.subTest(names=names):
                with self.assertRaises(ValueError):
                    self.repacker.validate_members([member(name) for name in names])

    def test_rejects_file_directory_conflicts_in_both_entry_orders(self):
        for names in [("a", "a/"), ("a", "a/b"), ("a/b", "a/b/c"), ("A", "a/b")]:
            for ordered in (names, names[::-1]):
                with self.subTest(names=ordered):
                    with self.assertRaises(ValueError):
                        self.repacker.validate_members([member(name) for name in ordered])

    def test_explicit_and_implicit_directories_can_coexist(self):
        infos = [member("a/b.cnut"), member("a/"), member("a/sub/c.js"), member("a/sub/")]
        self.assertEqual(len(self.repacker.validate_members(infos)), 4)

    def test_rejects_symlink_and_other_special_file_types(self):
        for kind in (stat.S_IFLNK, stat.S_IFIFO, stat.S_IFSOCK, stat.S_IFCHR, stat.S_IFBLK):
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    self.repacker.validate_members([member("a", kind | 0o644)])
        with self.assertRaises(ValueError):
            self.repacker.validate_members([member("volume", dos_attributes=0x08)])

    def test_rejects_conflicting_directory_metadata_and_nonempty_directory(self):
        cases = [member("a", stat.S_IFDIR | 0o755), member("a/", stat.S_IFREG | 0o644),
                 member("a", dos_attributes=0x10), member("a\\", size=1)]
        for info in cases:
            with self.subTest(name=info.filename, attributes=info.external_attr, size=info.file_size):
                with self.assertRaises(ValueError):
                    self.repacker.validate_members([info])

    def test_accepts_regular_file_and_directory_modes(self):
        infos = [member("a/", stat.S_IFDIR | 0o755, dos_attributes=0x10),
                 member("a/b", stat.S_IFREG | 0o644), member("c\\")]
        self.assertEqual([name for _, name in self.repacker.validate_members(infos)], ["a/", "a/b", "c/"])

    def test_rejects_encryption_flags(self):
        for flags in (1, 0x40, 0x41):
            with self.subTest(flags=flags):
                with self.assertRaises(ValueError):
                    self.repacker.validate_members([member("a", flags=flags)])


class ArchiveReadingTests(RepackCase):
    def test_reads_all_file_and_directory_bytes_without_extracting(self):
        raw = zip_fixture([("scripts\\", b""), ("scripts\\a.cnut", b"\x00\xff\r\n")])
        self.assertTrue(hasattr(self.repacker, "_read_members"), "Archive data validation is not implemented")
        rows = self.repacker._read_members(raw)
        self.assertEqual([(name, body) for _, name, body in rows],
                         [("scripts/", b""), ("scripts/a.cnut", b"\x00\xff\r\n")])

    def test_rejects_unsafe_archive_before_reading_any_member_payload(self):
        raw = zip_fixture([("first", b"unique-content-CRC"), ("../outside", b"bad")])
        raw = raw.replace(b"unique-content-CRC", b"broken-content-CRC", 1)
        self.assertTrue(hasattr(self.repacker, "_read_members"), "Archive data validation is not implemented")
        with self.assertRaises(ValueError):
            self.repacker._read_members(raw)

    def test_rejects_corrupted_payload_crc(self):
        raw = zip_fixture([("scripts\\a.cnut", b"unique-content-CRC")])
        raw = raw.replace(b"unique-content-CRC", b"broken-content-CRC", 1)
        self.assertTrue(hasattr(self.repacker, "_read_members"), "Archive data validation is not implemented")
        with self.assertRaises(zipfile.BadZipFile):
            self.repacker._read_members(raw)

    def test_rejects_non_zip_input(self):
        self.assertTrue(hasattr(self.repacker, "_read_members"), "Archive data validation is not implemented")
        with self.assertRaises(zipfile.BadZipFile):
            self.repacker._read_members(b"not a ZIP")


class RepackBoundaryTests(RepackCase):
    def setUp(self):
        super().setUp()
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source.zip"
        self.output = self.root / "output.zip"
        self.assertTrue(hasattr(self.repacker, "repack"), "Exact-source repack is not implemented")

    def test_rejects_wrong_length_before_creating_output(self):
        self.source.write_bytes(b"not the pinned release")
        before = self.source.read_bytes()
        with self.assertRaisesRegex(ValueError, "[Ss]ize|[Ll]ength|[Pp]in"):
            self.repacker.repack(self.source, self.output)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.source.read_bytes(), before)

    def test_rejects_wrong_hash_at_pinned_length_before_creating_output(self):
        self.source.write_bytes(b"x" * SOURCE_BYTES)
        before = self.source.read_bytes()
        with self.assertRaisesRegex(ValueError, "SHA-256|[Pp]in"):
            self.repacker.repack(self.source, self.output)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.source.read_bytes(), before)

    def test_preserves_existing_output_before_attempting_source_read(self):
        self.output.write_bytes(b"keep existing artifact")
        with self.assertRaises(FileExistsError):
            self.repacker.repack(self.source, self.output)
        self.assertEqual(self.output.read_bytes(), b"keep existing artifact")

    def test_preserves_source_when_source_and_output_are_same_path(self):
        self.source.write_bytes(b"keep source")
        with self.assertRaises(FileExistsError):
            self.repacker.repack(self.source, self.source)
        self.assertEqual(self.source.read_bytes(), b"keep source")

    def test_rejects_existing_output_directory(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            self.repacker.repack(self.source, self.output)
        self.assertTrue(self.output.is_dir())

    def test_preserves_dangling_output_symlink(self):
        missing = self.root / "missing.zip"
        try:
            self.output.symlink_to(missing)
        except (OSError, NotImplementedError) as error:
            self.skipTest("Host cannot create symlinks: " + str(error))
        with self.assertRaises(FileExistsError):
            self.repacker.repack(self.source, self.output)
        self.assertTrue(self.output.is_symlink())
        self.assertFalse(missing.exists())

    def test_rejects_source_symlink_without_modifying_target(self):
        target = self.root / "target.zip"
        target.write_bytes(b"keep source target")
        try:
            self.source.symlink_to(target)
        except (OSError, NotImplementedError) as error:
            self.skipTest("Host cannot create symlinks: " + str(error))
        with self.assertRaises(ValueError):
            self.repacker.repack(self.source, self.output)
        self.assertEqual(target.read_bytes(), b"keep source target")
        self.assertFalse(self.output.exists())

    def test_cli_failure_has_nonzero_status_and_no_success_json(self):
        self.source.write_bytes(b"wrong release")
        run = subprocess.run([sys.executable, "-B", str(HERE / "repack.py"),
                              "--source", str(self.source), "--output", str(self.output)],
                             capture_output=True, text=True, check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "")
        self.assertIn("error:", run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        self.assertFalse(self.output.exists())


class ExclusiveWriteTests(RepackCase):
    def setUp(self):
        super().setUp()
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name) / "output.zip"
        self.assertTrue(hasattr(self.repacker, "_write_exclusive"), "Safe output writing is not implemented")

    def test_exclusive_open_preserves_a_destination_created_after_preflight(self):
        self.output.write_bytes(b"another writer won")
        with self.assertRaises(FileExistsError):
            self.repacker._write_exclusive(self.output, b"new artifact")
        self.assertEqual(self.output.read_bytes(), b"another writer won")

    def test_write_failure_removes_its_partial_output(self):
        real_open = Path.open

        class FailingWriter:
            def __init__(self, stream):
                self.stream = stream

            def __enter__(self):
                self.stream.__enter__()
                return self

            def __exit__(self, *args):
                return self.stream.__exit__(*args)

            def fileno(self):
                return self.stream.fileno()

            def write(self, body):
                self.stream.write(body[:4])
                raise OSError("simulated full volume")

        def faulty_open(path, mode="r", *args, **kwargs):
            stream = real_open(path, mode, *args, **kwargs)
            return FailingWriter(stream) if path == self.output and mode == "xb" else stream

        with mock.patch.object(Path, "open", faulty_open):
            with self.assertRaisesRegex(OSError, "simulated full volume"):
                self.repacker._write_exclusive(self.output, b"complete artifact")
        self.assertFalse(self.output.exists())

    def test_failed_readback_removes_its_unverified_output(self):
        real_read = Path.read_bytes

        def faulty_read(path):
            body = real_read(path)
            return body + b"unexpected" if path == self.output else body

        with mock.patch.object(Path, "read_bytes", faulty_read):
            with self.assertRaisesRegex(OSError, "[Rr]eadback"):
                self.repacker._write_exclusive(self.output, b"complete artifact")
        self.assertFalse(self.output.exists())


@unittest.skipUnless(os.environ.get("BBRU_OFFP_ZIP"), "Set BBRU_OFFP_ZIP to the private exact OFF+ 4.0.7 ZIP")
class ExactReleaseTests(RepackCase):
    def setUp(self):
        super().setUp()
        self.source = Path(os.environ["BBRU_OFFP_ZIP"])
        self.original = self.source.read_bytes()
        self.assertEqual(len(self.original), SOURCE_BYTES)
        self.assertEqual(hashlib.sha256(self.original).hexdigest(), SOURCE_SHA256)
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.assertTrue(hasattr(self.repacker, "repack"), "Exact-source repack is not implemented")

    def test_repack_preserves_every_member_and_all_source_bytes(self):
        output = self.root / "canonical.zip"
        receipt = self.repacker.repack(self.source, output)
        with zipfile.ZipFile(io.BytesIO(self.original)) as original, zipfile.ZipFile(output) as normalized:
            expected = {info.orig_filename.replace("\\", "/"): original.read(info)
                        for info in original.infolist()}
            actual = {info.filename: normalized.read(info) for info in normalized.infolist()}
            self.assertEqual(actual, expected)
            self.assertEqual(len(normalized.infolist()), 255)
            self.assertEqual(sum(info.is_dir() for info in normalized.infolist()), 17)
            self.assertEqual(sum(info.file_size for info in normalized.infolist()), 3102160)
            self.assertEqual(sum(name.endswith(".cnut") for name in actual), 142)
            self.assertEqual(sum(name.endswith(".nut") for name in actual), 0)
            self.assertEqual(normalized.namelist(), sorted(expected))
            self.assertEqual(normalized.comment, b"")
            for info in normalized.infolist():
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(info.create_system, 3)
                self.assertEqual(info.extra, b"")
                self.assertEqual(info.comment, b"")
                self.assertEqual(info.external_attr,
                                 ((stat.S_IFDIR | 0o755) << 16 | 0x10) if info.is_dir()
                                 else (stat.S_IFREG | 0o644) << 16)
        self.assertEqual(receipt["source"]["sha256"], SOURCE_SHA256)
        self.assertEqual(receipt["output"]["sha256"], hashlib.sha256(output.read_bytes()).hexdigest())
        self.assertEqual(receipt["output"]["bytes"], output.stat().st_size)
        self.assertEqual(receipt["counts"], {"entries": 255, "files": 238, "directories": 17,
                                           "payload_bytes": 3102160, "changed_names": 255,
                                           "file_payloads_verified": 238})
        self.assertEqual(len(receipt["members"]), 255)
        self.assertEqual({row["path"] for row in receipt["members"]}, set(expected))
        for row in receipt["members"]:
            self.assertEqual(row["source_path"].replace("\\", "/"), row["path"])
            self.assertEqual(row["bytes"], len(expected[row["path"]]))
            self.assertEqual(row["source_sha256"], hashlib.sha256(expected[row["path"]]).hexdigest())
            self.assertEqual(row["output_sha256"], row["source_sha256"])
        self.assertFalse(receipt["installed"])
        self.assertFalse(receipt["integrated_into_vp5"])
        self.assertFalse(receipt["locale_complete"])
        self.assertFalse(receipt["gameplay_verified"])
        self.assertFalse(receipt["source_to_cnut_equivalence_verified"])
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_two_builds_are_byte_identical_and_have_same_member_evidence(self):
        first, second = self.root / "first.zip", self.root / "second.zip"
        first_receipt = self.repacker.repack(self.source, first)
        second_receipt = self.repacker.repack(self.source, second)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.assertEqual(first_receipt, second_receipt)
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_cli_emits_complete_json_manifest_and_only_the_requested_zip(self):
        import json

        output = self.root / "cli.zip"
        run = subprocess.run([sys.executable, "-B", str(HERE / "repack.py"),
                              "--source", str(self.source), "--output", str(output)],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        receipt = json.loads(run.stdout)
        self.assertEqual(receipt["output"]["sha256"], hashlib.sha256(output.read_bytes()).hexdigest())
        self.assertEqual(len(receipt["members"]), 255)
        self.assertEqual(list(self.root.iterdir()), [output])
        self.assertEqual(self.source.read_bytes(), self.original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
