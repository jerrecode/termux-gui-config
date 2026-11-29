import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from termux_gui_config import resolve, initialize, check
from termux_gui_config.appearance import bundled_palettes
from termux_gui_config.filetypes import load_catalog

class CoreTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home=Path(t.name)
        self.gui=self.home/".termux/gui"

    def test_read_only(self):
        before=list(self.home.iterdir())
        resolve(home=self.home)
        check(home=self.home)
        self.assertEqual(list(self.home.iterdir()),before)

    def test_init_idempotence_and_preservation(self):
        self.gui.mkdir(parents=True)
        (self.gui/"fonts.toml").write_text('[fonts]\ndefault="system"\n')
        terminal=self.gui.parent/"colors.properties"
        terminal.write_text("keep")
        first=initialize(home=self.home,offline=True)
        self.assertTrue(first["ok"],first)
        self.assertEqual(len(bundled_palettes()),9)
        self.assertTrue((self.gui/"fonts").is_symlink())
        self.assertEqual((self.gui/"fonts").readlink(),Path("../fonts"))
        def snapshot():
            return {str(p.relative_to(self.home)):(p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).hexdigest())
                    for p in self.home.rglob("*") if p.is_file() and not p.is_symlink()}
        before=snapshot()
        self.assertTrue(initialize(home=self.home,offline=True)["ok"])
        self.assertEqual(before,snapshot())
        self.assertEqual(terminal.read_text(),"keep")

    def test_per_key_inheritance(self):
        self.gui.mkdir(parents=True)
        (self.gui/"appearance.toml").write_text('[appearance]\npalette="oled-blue"\nicon_pack="missing"\n')
        app=self.home/".config/other-app"
        app.mkdir(parents=True)
        (app/"appearance.toml").write_text('[appearance]\npalette="oled-cyan"\n')
        x=resolve("other-app",home=self.home)
        self.assertEqual(x.palette,"oled-cyan")
        self.assertEqual(x.requested["icon_pack"],"missing")
        self.assertEqual(x.provenance["palette"],str(app/"appearance.toml"))
        self.assertEqual(x.icon_pack,"material-design")

    def test_partial_selection_preserves_comments(self):
        self.gui.mkdir(parents=True)
        cfg=self.gui/"appearance.toml"
        cfg.write_text('# keep me\n[appearance]\npalette="oled-cyan"\n')
        (self.gui/"fonts.toml").write_text('[fonts]\ndefault="system"\n')
        self.assertTrue(initialize(home=self.home,offline=True)["ok"])
        self.assertIn("# keep me",cfg.read_text())
        self.assertEqual(resolve(home=self.home).palette,"oled-cyan")

    def test_conflicting_font_link(self):
        self.gui.mkdir(parents=True)
        (self.gui/"fonts").mkdir()
        (self.gui/"fonts/keep").write_text("keep")
        r=initialize(home=self.home,offline=True)
        self.assertEqual(r["exit_code"],7)
        self.assertTrue((self.gui/"fonts/keep").is_file())
        self.assertTrue((self.gui/"filetypes.toml").is_file())

    def test_catalogue_filters(self):
        cat=load_catalog(home=self.home)
        self.assertEqual(cat.primary("a.TS"),"code")
        self.assertIn("video",cat.types("a.ts"))
        self.assertIn("archive",cat.types("a.tar.gz"))
        a=cat.compile(("image",),("json",))
        b=cat.compile(("video",))
        self.assertTrue(a.matches("A.JSON"))
        self.assertFalse(b.matches("A.JSON"))
        self.assertTrue(cat.compile(("unknown",)).matches("plain"))

    def test_cli_json_contract(self):
        self.gui.mkdir(parents=True)
        (self.gui/"fonts.toml").write_text('[fonts]\ndefault="system"\n')
        env={**os.environ,"HOME":str(self.home),"XDG_CONFIG_HOME":str(self.home/".config")}
        for flags in ([],["--offline"]):
            proc=subprocess.run([sys.executable,"-m","termux_gui_config","check","--repair","--json",*flags],
                                env=env,capture_output=True,text=True)
            self.assertEqual(proc.returncode,0,proc.stderr+proc.stdout)
            self.assertTrue(json.loads(proc.stdout)["ok"])

    def test_application_font_files_and_precedence(self):
        self.gui.mkdir(parents=True)
        (self.gui/"fonts.toml").write_text('[fonts]\ndefault="fonts/shared.ttf"\n')
        for app_id in ("termux-fswidgets", "termux-vidsem", "other-app"):
            app=self.home/".config"/app_id
            app.mkdir(parents=True)
            (app/"config.toml").write_text('[appearance]\nfont="fonts/config.ttf"\n')
            (app/"appearance.toml").write_text('[appearance]\npalette="oled-cyan"\nfont="fonts/appearance.ttf"\n')
            font_file=app/"fonts.toml"
            font_file.write_text('[fonts]\n')
            snap=resolve(app_id,home=self.home)
            self.assertEqual(snap.requested["font"],"fonts/appearance.ttf")
            font_file.write_text('[appearance]\npalette="graphite"\n[fonts]\ndefault="system"\n')
            snap=resolve(app_id,home=self.home)
            self.assertEqual(snap.font,"system")
            self.assertEqual(snap.palette,"oled-cyan")
            self.assertEqual(snap.provenance["font"],str(font_file))
            explicit=self.home/"request.toml"
            explicit.write_text('[appearance]\nfont="system"\n[fonts]\ndefault="fonts/explicit.ttf"\n')
            snap=resolve(app_id,home=self.home,config=explicit)
            self.assertEqual(snap.requested["font"],"fonts/explicit.ttf")
            self.assertEqual(snap.provenance["font"],str(explicit))
            snap=resolve(app_id,home=self.home,config=explicit,overrides={"font":"system"})
            self.assertEqual(snap.font,"system")
            self.assertEqual(snap.provenance["font"],"caller")
        self.assertEqual(resolve(home=self.home).requested["font"],"fonts/shared.ttf")
        self.assertFalse((self.gui/"palettes").exists())

    def test_legacy_application_font_inheritance_and_isolation(self):
        old=self.home/".config/tfsw"
        old.mkdir(parents=True)
        path=old/"fonts.toml"
        path.write_text('[fonts]\ndefault="system"\n')
        app=self.home/".config/termux-fswidgets"
        app.mkdir()
        (app/"appearance.toml").write_text('[appearance]\npalette="oled-cyan"\n')
        snap=resolve("termux-fswidgets",home=self.home)
        self.assertEqual(snap.font,"system")
        self.assertEqual(snap.provenance["font"],str(path))
        self.assertNotEqual(resolve("termux-vidsem",home=self.home).provenance["font"],str(path))
        (app/"config.toml").write_text('[appearance]\nfont="fonts/new.ttf"\n')
        self.assertEqual(resolve("termux-fswidgets",home=self.home).requested["font"],"fonts/new.ttf")
        self.assertFalse((self.home/".termux").exists())

    def test_invalid_application_font_config_fails_read_only(self):
        app=self.home/".config/termux-vidsem"
        app.mkdir(parents=True)
        p=app/"fonts.toml"
        for invalid in ('schema_version=2\n[fonts]\ndefault="system"\n',
                        'fonts="system"\n',
                        '[fonts]\ndefault=42\n'):
            p.write_text(invalid)
            with self.assertRaises(ValueError):
                resolve("termux-vidsem",home=self.home)
            self.assertEqual(p.read_text(),invalid)
        self.assertFalse((self.home/".termux").exists())
