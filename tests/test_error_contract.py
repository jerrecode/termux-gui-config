import errno
import unittest
from termux_gui_config.errors import AcquisitionError, DependencyError, CapabilityError, error_code
from termux_gui_config.lifecycle import _run
from unittest.mock import patch

class ErrorContractTests(unittest.TestCase):
    def test_error_categories(self):
        for error,code in ((ValueError("invalid"),2),(CapabilityError("unsupported"),3),
                           (AcquisitionError("hash"),4),(OSError(errno.EIO,"io"),5),
                           (DependencyError("missing"),6),(OSError(errno.ENOTSUP,"unsupported"),3)):
            self.assertEqual(error_code(error),code)

    def test_missing_lifecycle_executable(self):
        with patch("termux_gui_config.lifecycle.shutil.which",return_value=None):
            with self.assertRaises(DependencyError):
                _run(["missing"])
