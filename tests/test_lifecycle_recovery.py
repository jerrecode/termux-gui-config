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
