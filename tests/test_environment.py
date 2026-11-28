import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from termux_gui_config.paths import Paths
from termux_gui_config.environment import environment, bash_integration, BEGIN

class EnvironmentTests(unittest.TestCase):
    def test_idempotence_quote_and_remove(self):
        with tempfile.TemporaryDirectory(prefix="home ' quote ") as tmp:
            home=Path(tmp)
            paths=Paths.discover(home)
            bashrc=home/".bashrc"
            original="# user's comment\nexport MY_SETTING=42\n"
            bashrc.write_text(original)
            fragment=environment(paths,mutate=True)
            self.assertTrue(bash_integration(paths))
            before=bashrc.read_bytes()
            self.assertFalse(bash_integration(paths))
            self.assertEqual(bashrc.read_bytes(),before)
            self.assertEqual(bashrc.read_text().count(BEGIN),1)
            value=subprocess.check_output(["bash","-c",'. "$1"; printf "%s" "$TERMUX_GUI_HOME"',"bash",fragment],text=True)
            self.assertEqual(value,str(paths.gui))
            self.assertTrue(bash_integration(paths,remove=True))
            self.assertEqual(bashrc.read_text(),original)

    def test_symlink_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            other=home/"keep"
            other.write_text("keep")
            (home/".bashrc").symlink_to(other)
            with self.assertRaises(OSError):
                bash_integration(Paths.discover(home))
            self.assertEqual(other.read_text(),"keep")
