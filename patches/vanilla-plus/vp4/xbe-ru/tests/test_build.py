"""Bounded safety checks for the private localization builder."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

SOURCE = Path(__file__).resolve().parents[1] / 'build.py'
spec = importlib.util.spec_from_file_location('xbe_ru_builder', SOURCE)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def record():
    return {'id': 'test.dialogue', 'kind': 'literal',
            'english': '%name% has [color=#ffffff]3[/color] arrows.',
            'russian': 'У %name% есть [color=#ffffff]3[/color] стрелы.'}


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.corpus = self.root / 'reviewed.json'
        self.corpus.write_text(json.dumps([record()], ensure_ascii=False), encoding='utf-8')
        self.pin = hashlib.sha256(self.corpus.read_bytes()).hexdigest()

    def test_hash_change_stops_before_output(self):
        self.corpus.write_bytes(self.corpus.read_bytes()+b' ')
        output = self.root / 'candidate.zip'
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            builder.build(self.corpus, self.pin, output)
        self.assertFalse(output.exists())

    def test_existing_deliverable_is_preserved(self):
        output = self.root / 'candidate.zip'
        output.write_bytes(b'accepted deliverable')
        with self.assertRaises(FileExistsError):
            builder.build(self.corpus, self.pin, output)
        self.assertEqual(output.read_bytes(), b'accepted deliverable')

    def test_display_contract_rejects_lost_variables_tags_and_numbers(self):
        for ru in ['У наёмника есть [color=#ffffff]3[/color] стрелы.',
                   'У %name% есть [color=#ffffff]4[/color] стрелы.',
                   'У %name% есть [color=#000000]3[/color] стрелы.']:
            with self.subTest(ru=ru), self.assertRaises(ValueError):
                row = record()
                row['russian'] = ru
                builder.validate([row])

    def test_pattern_requires_unique_and_preserved_captures(self):
        row = {'id': 'test.pattern', 'kind': 'dynamic_template',
               'english': 'Once <name:str> met <name:str>.',
               'russian': 'Однажды <name> встретил <name>.'}
        with self.assertRaisesRegex(ValueError, 'source capture'):
            builder.validate([row])
        row['english'] = 'Once <first:str> met <second:str>.'
        with self.assertRaisesRegex(ValueError, 'replacement captures'):
            builder.validate([row])

    def test_conflicting_shared_key_is_rejected(self):
        other = copy.deepcopy(record())
        other['id'] = 'test.other_location'
        other['russian'] = 'Стрел у %name%: [color=#ffffff]3[/color].'
        with self.assertRaisesRegex(ValueError, 'Conflicting translations'):
            builder.validate([record(), other])

    def test_technical_sprite_key_is_rejected(self):
        row = {'id': 'test.sprite', 'kind': 'literal', 'english': 'body', 'russian': 'Тело'}
        with self.assertRaisesRegex(ValueError, 'technical'):
            builder.validate([row])

    def test_archive_reproducibility_and_truthful_status(self):
        a, b = self.root / 'a.zip', self.root / 'b.zip'
        first = builder.build(self.corpus, self.pin, a)
        second = builder.build(self.corpus, self.pin, b)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(first, second)
        self.assertFalse(first['installed'])
        self.assertFalse(first['native_verified'])
        with zipfile.ZipFile(a) as archive:
            self.assertEqual(set(archive.namelist()), {builder.PRELOAD, builder.DATA})
            self.assertIsNone(archive.testzip())
            self.assertIn('%name%', archive.read(builder.DATA).decode('utf-8'))


if __name__ == '__main__':
    unittest.main()
