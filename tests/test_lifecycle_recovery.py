import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from termux_gui_config import lifecycle as lc
from termux_gui_config.paths import Paths
from termux_gui_config.appearance import publish_new

class LifecycleRecoveryTests(unittest.TestCase):
    def test_interrupted_transition_rolls_forward(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=Paths.discover(tmp)
            with lc._locked(paths) as base:
                a=base/("release-"+"a"*32)
                b=base/("release-"+"b"*32)
                for p in (a,b):
                    p.mkdir()
                    publish_new(p/".owner",lc.MARK)
                lc._switch(base,"current",a)
                original=lc._switch
                def fail_second(base,name,target):
                    if name=="previous":
                        raise OSError("simulated interruption")
                    original(base,name,target)
                with patch.object(lc,"_switch",side_effect=fail_second):
                    with self.assertRaises(OSError):
                        lc._transition(base,b,a)
                self.assertTrue((base/".transaction.json").is_file())
                self.assertEqual(lc._target(base,"current"),b)
            with lc._locked(paths) as base:
                self.assertEqual(lc._target(base,"current"),b)
                self.assertEqual(lc._target(base,"previous"),a)
                self.assertFalse((base/".transaction.json").exists())

    def test_transaction_refuses_unknown_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=Paths.discover(tmp)
            with lc._locked(paths) as base:
                a=base/("release-"+"a"*32)
                a.mkdir()
                publish_new(a/".owner",lc.MARK)
                lc._switch(base,"current",a)
                publish_new(base/".transaction.json",json.dumps({"schema_version":1,"before":{"current":None,"previous":None},"after":{"current":None,"previous":None}}))
                with self.assertRaises(ValueError):
                    lc._recover_transaction(base)
                self.assertEqual(lc._target(base,"current"),a)

    def test_record_detects_tampered_installed_bytes(self):
        import base64
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            release=Path(tmp)
            site=release/"site"
            names=("__init__.py","cli.py","defaults/Roboto-Regular.ttf","defaults/material-icons.json")
            rows=[]
            for name in names:
                p=site/"termux_gui_config"/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(b"test")
                digest=base64.urlsafe_b64encode(hashlib.sha256(b"test").digest()).rstrip(b"=").decode()
                rows.append(f"termux_gui_config/{name},sha256={digest},4\n")
            info=site/"termux_gui_config-0.dist-info"
            info.mkdir()
            (info/"RECORD").write_text("".join(rows))
            self.assertTrue(lc._verify_record(release)["ok"])
            (site/"termux_gui_config/cli.py").write_bytes(b"evil")
            report=lc._verify_record(release)
            self.assertFalse(report["ok"])
            self.assertIn("hash mismatch",report["error"])
