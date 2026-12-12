"""Run with python -B test_delta.py. No game files or network required."""
from pathlib import Path
import json
import unittest
from unittest.mock import Mock

HERE=Path(__file__).resolve().parent
try:
    import delta
except ModuleNotFoundError as e:
    if e.name!='delta':
        raise
    delta=None


class DeltaTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(delta, 'Missing offline localization recipe')

    def test_inventory(self):
        rows=delta.translations()
        self.assertEqual({k:len(v) for k,v in rows.items()},
                         dict(descriptions=48,traits=47,mottos=103,situations=7,base=4,relations=9))
        self.assertTrue(all(any('А'<=c<='я' or c in 'Ёё' for c in value) for group in rows.values() for value in group))

    def test_foreign_base_refused(self):
        with self.assertRaises(ValueError):
            delta.base_rows([['altered']*4,['unknown']*9])

    def test_invalid_archive_refused(self):
        with self.assertRaises(ValueError):
            delta.build(b'foreign core', b'foreign companion', [])

    def test_role_specific_pairing(self):
        self.assertEqual(delta.pairs(['a','b'],['один','два']),{'a':'один','b':'два'})
        for keys in (['a','a'],['a'],['a','b','c']):
            with self.assertRaises(ValueError):
                delta.pairs(keys,['один','два'])

    def test_compact_harbor_and_motto(self):
        rows=delta.translations()
        self.assertEqual(len(rows['descriptions'][11].splitlines()),3)
        self.assertEqual(rows['mottos'][18],'Гончие, за добычей!')
        self.assertLessEqual(max(len(s.splitlines()) for s in rows['descriptions']),5)
        self.assertLessEqual(max(len(s.splitlines()) for s in rows['mottos']),2)

    def test_separate_trait_rows(self):
        self.assertIn('result+=(pos==0 ? "" : "\\n")+out;',delta.template())
        self.assertIn('if(out==part) return text;',delta.template())

    def test_template(self):
        template=delta.template()
        self.assertEqual(len([s for s in template.splitlines() if '@@' in s]),6)
        self.assertNotIn('mods_hookExactClass',template)
        self.assertNotIn('onDeserialize',template)
        self.assertNotIn('getroottable',template)

    def test_safe_output(self):
        path=Mock()
        path.open.side_effect=FileExistsError
        with self.assertRaises(FileExistsError):
            delta.save(path,b'invalid')
        path.open.assert_called_once_with('xb')

    def test_incomplete_base_table(self):
        with self.assertRaisesRegex(ValueError,'Relation table drift'):
            delta.labels_from_functions({'literals':[{'value':'x'}]*44},{'instructions':[]})

    def test_preimage_required_for_member(self):
        parent=Mock()
        parent.read.return_value=b'unsupported'
        with self.assertRaisesRegex(ValueError,'anchors'):
            delta.render(parent,'')

    def test_strings_roundtrip(self):
        for text in ['кириллица','«Девиз»','a"b','\\', 'first\nsecond']:
            self.assertEqual(json.loads(delta.sq(text)),text)


if __name__=='__main__':
    unittest.main(verbosity=2)
