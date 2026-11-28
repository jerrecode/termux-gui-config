import errno
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from termux_gui_config import initialize, check
from termux_gui_config.appearance import publish_bytes
from termux_gui_config.fonts import initialize_fonts
from termux_gui_config.lifecycle import _locked, _store, _owned_marker
from termux_gui_config.paths import Paths
from termux_gui_config.errors import CapabilityError

class AndroidPublicationTests(unittest.TestCase):
    def test_missing_hardlink_api_full_bootstrap(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(os,"link",None,create=True):
            # Force the actual bundled font copy, independent of host font files.
            self.assertTrue(initialize_fonts(tmp,fallback_sources=())["available"])
            result=initialize(home=tmp,offline=True)
            self.assertTrue(result["ok"],result)
            self.assertTrue(check(home=tmp)["ok"])
            self.assertTrue(initialize(home=tmp,offline=True)["ok"])
            self.assertFalse(list(Path(tmp).rglob(".appearance-*")))
            self.assertFalse(list(Path(tmp).rglob(".gui-font-*")))

    def test_no_clobber_with_missing_link(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(os,"link",None,create=True):
            p=Path(tmp)/"data"
            self.assertTrue(publish_bytes(p,b"first"))
            self.assertFalse(publish_bytes(p,b"second"))
            self.assertEqual(p.read_bytes(),b"first")
            q=Path(tmp)/"dangling"
            q.symlink_to("nonexistent")
            self.assertFalse(publish_bytes(q,b"third"))
            self.assertTrue(q.is_symlink())
            self.assertFalse((Path(tmp)/"nonexistent").exists())

    def test_denied_hardlinks(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(os,"link",side_effect=PermissionError(errno.EPERM,"denied"),create=True):
            p=Path(tmp)/"data"
            self.assertTrue(publish_bytes(p,b"content"))
            self.assertEqual(p.read_bytes(),b"content")

    def test_empty_installation_store_recovery(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(os,"link",None,create=True):
            paths=Paths.discover(tmp)
            base=_store(paths)
            base.mkdir(parents=True,mode=0o700)
            with _locked(paths) as recovered:
                self.assertEqual(recovered,base)
                self.assertTrue(_owned_marker(base))

    def test_nonempty_unowned_installation_store_preserved(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(os,"link",None,create=True):
            paths=Paths.discover(tmp)
            base=_store(paths)
            base.mkdir(parents=True,mode=0o700)
            (base/"custom").write_text("preserve")
            with self.assertRaises(ValueError):
                with _locked(paths):
                    self.fail("adopted nonempty directory")
            self.assertEqual((base/"custom").read_text(),"preserve")
            self.assertFalse((base/".owner").exists())

    def test_no_unsafe_fallback_when_rename_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(os,"link",None,create=True), patch("termux_gui_config.publication._rename_noreplace",side_effect=CapabilityError("unavailable")):
            p=Path(tmp)/"data"
            with self.assertRaises(CapabilityError):
                publish_bytes(p,b"content")
            self.assertFalse(p.exists())
            self.assertEqual(list(Path(tmp).iterdir()),[])
