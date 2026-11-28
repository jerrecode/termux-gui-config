import base64
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from termux_gui_config import initialize, resolve
from termux_gui_config.icons import IconRegistry, bundled, _checked_asset
from termux_gui_config.filetypes import load_catalog

class RobustnessTests(unittest.TestCase):
    def test_fresh_concurrent_init(self):
        with tempfile.TemporaryDirectory() as tmp:
            with ThreadPoolExecutor(max_workers=4) as pool:
                results=list(pool.map(lambda _:initialize(home=tmp,offline=True),range(4)))
            self.assertTrue(all(r["ok"] for r in results),results)

    def test_independent_stages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux/gui"
            root.mkdir(parents=True)
            (root/"icons").write_text("keep")
            result=initialize(home=tmp,offline=True)
            self.assertFalse(result["ok"])
            self.assertEqual(result["stages"]["fonts"]["status"],"ok")
            self.assertEqual(result["stages"]["filetypes"]["status"],"ok")
            self.assertEqual((root/"icons").read_text(),"keep")

    def test_download_failure_and_hash_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry=IconRegistry(tmp)
            with patch("urllib.request.urlopen",side_effect=OSError("offline")) as mock:
                self.assertEqual(registry.install(download=True),"material-design")
                self.assertEqual(mock.call_count,1)
            asset=bundled()["assets"]["file"]
            data=base64.b64decode(asset["png"])
            with self.assertRaises(ValueError):
                _checked_asset("file",data[:-1]+b"x")

    def test_future_schema_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux/gui"
            root.mkdir(parents=True)
            p=root/"appearance.toml"
            p.write_text('schema_version=999\n[appearance]\npalette="oled-blue"\n')
            original=p.read_bytes()
            self.assertFalse(initialize(home=tmp,offline=True)["ok"])
            self.assertEqual(p.read_bytes(),original)
            with self.assertRaises(ValueError):
                resolve(home=tmp)

    def test_category_replacement_and_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux/gui"
            root.mkdir(parents=True)
            (root/"filetypes.toml").write_text('[filetypes]\nimage=[]\ncustom=["foo"]\n')
            app=Path(tmp)/".config/demo"
            app.mkdir(parents=True)
            (app/"filetypes.toml").write_text('[filetypes]\ncustom=["bar"]\n')
            with patch.dict("os.environ",{"XDG_CONFIG_HOME":"/unrelated/config"}):
                cat=load_catalog(home=tmp,app_id="demo")
            self.assertEqual(cat.types("a.jpg"),("unknown",))
            self.assertEqual(cat.types("a.foo"),("unknown",))
            self.assertEqual(cat.types("a.bar"),("custom",))
            self.assertIn("video",cat.types("a.mp4"))
