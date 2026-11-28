"""Exercise real wheel installation from a disposable checkout and HOME."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

class LifecycleTests(unittest.TestCase):
    def test_managed_install_update_rollback_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            source=tmp/"source"
            source.mkdir()
            shutil.copytree(ROOT/"src",source/"src")
            shutil.copytree(ROOT/"scripts",source/"scripts")
            for name in ("pyproject.toml","README.md","install.sh","update.sh","uninstall.sh"):
                shutil.copy2(ROOT/name,source/name)
            home=tmp/"home"
            home.mkdir()
            env=dict(os.environ)
            for key in ("XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_STATE_HOME","XDG_CACHE_HOME","PYTHONPATH"):
                env.pop(key,None)
            env.update(HOME=str(home),PIP_DISABLE_PIP_VERSION_CHECK="1")
            bashrc=home/".bashrc"
            bashrc.write_text("# preserve\n")
            def run(*args):
                proc=subprocess.run(list(map(str,args)),env=env,capture_output=True,text=True)
                self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
                return json.loads(proc.stdout)
            first=run("bash",source/"install.sh","--offline")
            exe=home/".local/bin/termux-gui-config"
            self.assertTrue(run(exe,"check","--json")["ok"])
            self.assertTrue(run(exe,"check","--repair","--json","--offline")["ok"])
            second=run("bash",source/"update.sh","--offline")
            self.assertNotEqual(first["release"],second["release"])
            self.assertEqual(run(exe,"rollback")["active"],first["release"])
            palette=home/".termux/gui/palettes/oled-blue.toml"
            self.assertTrue(palette.is_file())
            run(exe,"uninstall")
            self.assertFalse(exe.exists())
            self.assertTrue(palette.is_file())
            self.assertTrue((home/".termux/gui/fonts").is_symlink())
            self.assertEqual(bashrc.read_text(),"# preserve\n")
