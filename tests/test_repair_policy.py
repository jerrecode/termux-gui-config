from pathlib import Path
import tempfile
import unittest
from termux_gui_config import initialize, resolve, check
from termux_gui_config.fonts import initialize_fonts

class RepairPolicyTests(unittest.TestCase):
    def test_explicit_selection_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux/gui"
            root.mkdir(parents=True)
            a=root/"appearance.toml"
            f=root/"fonts.toml"
            a.write_text('[appearance]\npalette="missing" # preserve\nicon_pack="missing"\n')
            f.write_text('[fonts]\ndefault="fonts/missing.ttf"\n')
            self.assertFalse(initialize(home=tmp,offline=True)["ok"])
            self.assertIn('"missing"',a.read_text())
            self.assertTrue(initialize(home=tmp,offline=True,fix_selections=True)["ok"])
            self.assertIn("# preserve",a.read_text())
            self.assertEqual(len(list(root.glob("appearance.toml.tgc-backup-*"))),1)
            self.assertEqual(len(list(root.glob("fonts.toml.tgc-backup-*"))),1)
            self.assertTrue(check(home=tmp)["ok"])

    def test_repair_never_overwrites_future_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux/gui"
            root.mkdir(parents=True)
            a=root/"appearance.toml"
            a.write_text('schema_version=9\n[appearance]\npalette="missing"\n')
            before=a.read_bytes()
            self.assertFalse(initialize(home=tmp,offline=True,fix_selections=True)["ok"])
            self.assertEqual(a.read_bytes(),before)

    def test_font_metadata_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            initialize_fonts(tmp,fallback_sources=())
            store=Path(tmp)/".termux/fonts"
            metadata=store/"font.ttf.SOURCE.json"
            before=metadata.read_bytes()
            metadata.unlink()
            initialize_fonts(tmp,fallback_sources=())
            self.assertEqual(metadata.read_bytes(),before)

    def test_legacy_malformed_does_not_hide_canonical_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux/gui"
            root.mkdir(parents=True)
            (root.parent/"icons.toml").write_text("[broken")
            (root/"appearance.toml").write_text('[appearance]\npalette="oled-cyan"\n')
            self.assertEqual(resolve(home=tmp).palette,"oled-cyan")
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
