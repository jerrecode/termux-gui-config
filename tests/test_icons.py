import base64
from pathlib import Path
import tempfile
import unittest

from termux_gui_config.icons import IconRegistry, IconRenderer, category, bundled, tint_material, _checked_asset, PACK
from termux_gui_config.verification import validate_png

class IconTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.registry=IconRegistry(self.home)

    def test_categories(self):
        for name,kind,expected in [
            ("a.jpg","directory","directory"),("plain","file","file"),("readme.md","file","text"),
            ("program.py","file","code"),("movie.MP4","file","video"),("pic.PNG","file","image"),
            ("a.pdf","file","pdf"),("file.tar.gz","file","archive"),("settings.toml","file","config"),
            ("a.mp3","file","audio"),("script.ts","file","code")]:
            self.assertEqual(category(name,kind),expected)

    def test_bundled_integrity_and_tint(self):
        for role,asset in bundled()["assets"].items():
            data=_checked_asset(role,base64.b64decode(asset["png"],validate=True))
            self.assertEqual(validate_png(data,256),(96,96))
            self.assertEqual(validate_png(tint_material(data,(57,139,255)),256),(96,96))

    def test_offline_bootstrap(self):
        self.assertEqual(self.registry.install(download=False),PACK)
        self.assertEqual(self.registry.packs(),[PACK])
        icon=IconRenderer(self.registry,palette={"icon_file":"#398BFF"})
        self.assertEqual(validate_png(icon.get("file"),256),(96,96))
        self.assertEqual(icon.get("file"),icon.get("file"))

    def test_reuse_existing_pack_and_preserve_config(self):
        p=self.registry.root/"existing"
        p.mkdir(parents=True)
        for role in ("directory","file"):
            (p/(role+".png")).write_bytes(base64.b64decode(bundled()["assets"][role]["png"]))
        self.assertEqual(self.registry.install(download=False),"existing")
        self.assertFalse((self.registry.root/PACK).exists())
        self.registry.config.write_text('[appearance]\nicon_pack="existing"\n')
        previous=self.registry.config.read_bytes()
        self.registry.install(download=False)
        self.assertEqual(self.registry.config.read_bytes(),previous)
        # Missing roles use the bundled icons, not arbitrary file reads.
        self.assertEqual(validate_png(IconRenderer(self.registry).get("video"),256),(96,96))

    def test_legacy_material_migration(self):
        p=self.registry.legacy_root/"material-tfsw"
        p.mkdir(parents=True)
        for role,asset in bundled()["assets"].items():
            (p/(role+".png")).write_bytes(base64.b64decode(asset["png"]))
        old=self.home/".termux"/"icons.toml"
        old.write_text('[icons]\npack="material-tfsw"\n')
        self.assertEqual(self.registry.install(download=False),PACK)
        self.assertTrue((self.registry.root/PACK/"directory.png").exists())
        self.assertTrue(p.is_dir())
        self.assertIn("material-tfsw",old.read_text())
        self.assertEqual(self.registry.packs(),[PACK])

    def test_legacy_custom_pack_is_reused(self):
        p=self.registry.legacy_root/"custom"
        p.mkdir(parents=True)
        for role in ("directory","file"):
            (p/(role+".png")).write_bytes(base64.b64decode(bundled()["assets"][role]["png"]))
        self.assertEqual(self.registry.install(download=False),"custom")
        self.assertFalse((self.registry.root/PACK).exists())
        self.assertTrue(p.is_dir())

    def test_symlink_and_invalid_pack(self):
        p=self.registry.root/"bad"
        p.mkdir(parents=True)
        (p/"directory.png").symlink_to("/etc/passwd")
        self.assertEqual(self.registry.packs(),[])
        self.assertIsNone(self.registry._find("../bad","directory"))

