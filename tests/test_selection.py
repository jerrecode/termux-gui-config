import tempfile
import unittest
from pathlib import Path
from termux_gui_config import initialize, resolve
from termux_gui_config.bootstrap import select_resource
from termux_gui_config.resources import palettes, icons, fonts, filetypes

class SelectionTests(unittest.TestCase):
    def test_select_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            self.assertTrue(initialize(home=home,offline=True)["ok"])
            path=home/".termux/gui/appearance.toml"
            before=path.read_text()
            path.write_text(before.replace('palette = "oled-blue"','palette = "oled-blue" # keep'))
            self.assertEqual(select_resource("palettes","oled-cyan",home=home)["selected"],"oled-cyan")
            self.assertEqual(resolve(home=home).palette,"oled-cyan")
            self.assertIn("# keep",path.read_text())
            self.assertEqual(len(list(path.parent.glob("appearance.toml.tgc-backup-*"))),1)
            self.assertFalse(select_resource("palettes","oled-cyan",home=home)["changed"])
            with self.assertRaises(ValueError):
                select_resource("palettes","../invalid",home=home)
            self.assertEqual(palettes.contrast_ratio("#000000","#FFFFFF"),21)
            self.assertTrue(icons.resolve("directory",home=home).startswith(b"\x89PNG"))
            self.assertTrue(fonts.resolve(home=home).is_file())
            self.assertEqual(filetypes.load(home=home).primary("a.ts"),"code")
