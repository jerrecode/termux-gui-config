from pathlib import Path
import tempfile
import unittest
from termux_gui_config import initialize, check
from termux_gui_config.icons import IconRegistry, STAGE_MARKER

class StagingTests(unittest.TestCase):
    def test_resume_complete_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            registry=IconRegistry(tmp)
            target=registry.root/"material-design"
            stage=registry.root/".gui-icons-interrupted"
            stage.mkdir()
            (stage/".owner").write_text(STAGE_MARKER)
            target.rename(stage/"material-design")
            self.assertTrue(registry.staging_report()[0]["recoverable"])
            self.assertFalse(check(home=tmp)["ok"])
            self.assertFalse(target.exists())
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            self.assertTrue(target.is_dir())
            self.assertFalse(stage.exists())

    def test_preserve_unrecognized_and_incomplete_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry=IconRegistry(tmp)
            unknown=registry.root/".gui-icons-user"
            unknown.mkdir(parents=True)
            (unknown/"keep").write_text("user")
            partial=registry.root/".gui-icons-partial"
            partial.mkdir()
            (partial/".owner").write_text(STAGE_MARKER)
            (partial/"material-design").mkdir()
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            self.assertEqual((unknown/"keep").read_text(),"user")
            self.assertTrue(partial.exists())
            self.assertEqual(len(registry.staging_report()),2)
