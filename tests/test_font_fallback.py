import hashlib
import json
from importlib.resources import files
from pathlib import Path
import tempfile
import unittest
from termux_gui_config.fonts import initialize_fonts, resolve_font

class FontFallbackTests(unittest.TestCase):
    def test_verified_bundled_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            result=initialize_fonts(home,fallback_sources=())
            self.assertTrue(result["available"],result)
            path=resolve_font(home=home)
            manifest=json.loads(files("termux_gui_config").joinpath("defaults","Roboto-SOURCE.json").read_text())
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),manifest["sha256"])
            self.assertTrue((home/".termux/fonts/font.ttf.UPSTREAM-LICENSE.txt").is_file())
            self.assertFalse((home/".termux/font.ttf").exists())

    def test_missing_without_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=initialize_fonts(Path(tmp),fallback_sources=(),bundled_fallback=False)
            self.assertFalse(result["available"])
