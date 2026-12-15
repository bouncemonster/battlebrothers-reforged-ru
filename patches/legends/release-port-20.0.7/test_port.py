"""Source-only regression cases. No archives are written."""
from pathlib import Path
import runpy, unittest, io, hashlib
api=runpy.run_path(str(Path(__file__).with_name("port.py")))

class Guards(unittest.TestCase):
    def test_conflict(self):
        old=b"before"
        new=b"after"
        change=lambda a,b,c:api["replace_once"](a,b,c,old,new)
        self.assertEqual(change(old,new,b"RU\n"+old),b"RU\n"+new)
        for args in ((old,new+b"x",old),(old,new,old+old),(old,new,b""),(old+old,new,old)):
            with self.assertRaises(ValueError): change(*args)
    def test_compat(self):
        blob=b"test"*90000
        self.assertEqual(api["streaming_digest"](io.BytesIO(blob),"sha256").digest(),hashlib.sha256(blob).digest())
    def test_inheritance(self):
        with self.assertRaises(ValueError):
            api["inherited"](Path(__file__).with_name("review.json"),{"other":b"bad"})
    def test_assets_required(self):
        for mode in ("--out","--verify-only"):
            with self.assertRaises(ValueError):api["require_assets"](mode=="--review-only",None)
        api["require_assets"](True,None)
    def test_no_downgrade(self):
        with self.assertRaises(ValueError):api["require_assets"](False,Path("mod_legends-assets-20.0.6.zip"))
    def test_preload(self):
        with self.assertRaises(ValueError):api["edit_preload"](b"mod_legends = 20.0.6")

if __name__=="__main__":
    unittest.main()
