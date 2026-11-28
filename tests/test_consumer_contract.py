import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class ConsumerContractTests(unittest.TestCase):
    def test_tfsw_subprocess_contract(self):
        # Matches the existing TFSW integration boundary at 766aedaa:
        # PATH or ~/.local/bin, check --repair --json [--offline], exit status.
        executable=shutil.which("termux-gui-config")
        if executable is None:
            self.skipTest("installed CLI required")
        with tempfile.TemporaryDirectory() as tmp:
            env={**os.environ,"HOME":tmp}
            for k in ("XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_STATE_HOME","XDG_CACHE_HOME"):
                env.pop(k,None)
            for flags in ([],["--offline"]):
                p=subprocess.run([executable,"check","--repair","--json",*flags],env=env,capture_output=True,text=True)
                self.assertEqual(p.returncode,0,p.stderr+p.stdout)
                self.assertTrue(json.loads(p.stdout)["ok"])
            root=Path(tmp)/".termux/gui"
            (root/"appearance.toml").write_text('[appearance]\npalette="not-found"\nicon_pack="material-design"\n')
            p=subprocess.run([executable,"check","--repair","--json","--offline"],env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,7)
            self.assertFalse(json.loads(p.stdout)["ok"])
            self.assertIn("not-found",(root/"appearance.toml").read_text())
