from importlib.resources import files
from pathlib import Path
import hashlib
import tempfile
import unittest
from termux_gui_config import initialize
from termux_gui_config.fonts import initialize_fonts

class FontSeedIdempotenceTests(unittest.TestCase):
    def test_local_seed_matching_pinned_font_is_complete_on_first_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux"
            root.mkdir()
            terminal=root/"font.ttf"
            terminal.write_bytes(files("termux_gui_config").joinpath("defaults","Roboto-Regular.ttf").read_bytes())
            original=terminal.read_bytes()
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            store=root/"fonts"
            self.assertTrue((store/"font.ttf.SOURCE.json").is_file())
            self.assertTrue((store/"font.ttf.UPSTREAM-LICENSE.txt").is_file())
            def snapshot():
                return {str(p.relative_to(root)):(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns)
                        for p in root.rglob("*") if p.is_file() and not p.is_symlink()}
            before=snapshot()
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            self.assertEqual(snapshot(),before)
            self.assertEqual(terminal.read_bytes(),original)
