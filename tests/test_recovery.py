import base64
from pathlib import Path
import tempfile
import unittest
from termux_gui_config import initialize, check
from termux_gui_config.icons import IconRegistry, bundled

class RecoveryTests(unittest.TestCase):
    def test_missing_owned_roles_recovered_without_replacing_custom(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            registry=IconRegistry(tmp)
            root=registry.root/"material-design"
            custom=base64.b64decode(bundled()["assets"]["video"]["png"])
            (root/"image.png").write_bytes(custom)
            (root/"file.png").unlink()
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            self.assertEqual((root/"image.png").read_bytes(),custom)
            audit=registry.audit_default()["roles"]
            self.assertEqual(audit["file"],"verified_upstream")
            self.assertEqual(audit["image"],"custom")

    def test_incomplete_packs_do_not_combine(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=IconRegistry(tmp)
            for base,role in ((r.root/"custom","file"),(r.legacy_root/"custom","directory")):
                base.mkdir(parents=True)
                (base/(role+".png")).write_bytes(base64.b64decode(bundled()["assets"][role]["png"]))
            self.assertNotIn("custom",r.packs())

    def test_malformed_appearance_does_not_block_icon_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/".termux/gui"
            root.mkdir(parents=True)
            p=root/"appearance.toml"
            p.write_text("[appearance")
            result=initialize(home=tmp,offline=True)
            self.assertEqual(result["stages"]["icons"]["status"],"ok")
            self.assertEqual(result["stages"]["appearance"]["status"],"error")
            self.assertEqual(p.read_text(),"[appearance")

    def test_check_does_not_restore_missing_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            initialize(home=tmp,offline=True)
            r=IconRegistry(tmp)
            p=r.root/"material-design/video.png"
            p.unlink()
            report=check(home=tmp)
            self.assertFalse(p.exists())
            self.assertEqual(report["stages"]["icons"]["detail"]["default_audit"]["roles"]["video"],"missing")
