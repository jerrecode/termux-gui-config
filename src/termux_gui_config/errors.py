"""Stable process error categories; partial repair remains its own status."""
import errno

class AcquisitionError(ValueError):
    """Acquisition or integrity verification failed."""

class DependencyError(RuntimeError):
    """A necessary executable or build dependency is unavailable."""

class CapabilityError(RuntimeError):
    """The requested operation is not supported by this environment."""

def error_code(exc, *, lifecycle=False):
    if isinstance(exc, AcquisitionError):
        return 4
    if isinstance(exc, DependencyError):
        return 6
    if isinstance(exc, CapabilityError):
        return 3
    if isinstance(exc, OSError):
        if exc.errno in {errno.ENOSYS,errno.ENOTSUP,errno.EOPNOTSUPP}:
            return 3
        return 5
    if isinstance(exc,(ValueError,KeyError,TypeError)):
        return 2
    return 5 if lifecycle else 2
