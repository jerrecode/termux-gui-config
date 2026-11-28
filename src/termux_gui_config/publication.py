"""Atomic no-clobber publication on Linux and Android.

Android CPython deliberately omits os.link. Use the libc renameat2 interface
with RENAME_NOREPLACE, never a check followed by a replacing rename.
"""
import errno
import os
from .errors import CapabilityError

_AT_FDCWD=-100
_RENAME_NOREPLACE=1
_UNAVAILABLE={errno.ENOSYS,errno.ENOTSUP,errno.EOPNOTSUPP,errno.EINVAL,errno.EPERM,errno.EACCES,errno.EXDEV,errno.EMLINK}

def _rename_noreplace(source,target):
    try:
        import ctypes
    except ImportError as exc:
        raise CapabilityError("atomic publication requires libc renameat2 when hard links are unavailable") from exc
    rename=None
    # The process symbol table normally exposes libc. Bionic also supports
    # opening libc.so explicitly; Linux glibc uses libc.so.6.
    for library in (None,"libc.so","libc.so.6"):
        try:
            rename=ctypes.CDLL(library,use_errno=True).renameat2
            break
        except (AttributeError,OSError):
            continue
    if rename is None:
        raise CapabilityError("libc renameat2 unavailable; refusing non-atomic file publication")
    rename.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    rename.restype=ctypes.c_int
    ctypes.set_errno(0)
    if rename(_AT_FDCWD,os.fsencode(source),_AT_FDCWD,os.fsencode(target),_RENAME_NOREPLACE)==0:
        return True
    code=ctypes.get_errno()
    if code==errno.EEXIST:
        return False
    if code in _UNAVAILABLE:
        raise CapabilityError("atomic no-replace rename unavailable: "+os.strerror(code))
    raise OSError(code,os.strerror(code),str(target))

def publish_staged(source,target):
    """Publish a fully written sibling file; leave existing entries untouched.

    The hard-link backend leaves source in place; renameat2 consumes source.
    Callers must remove a remaining temporary file in their finally block.
    """
    link=getattr(os,"link",None)
    if link is not None:
        try:
            link(source,target,follow_symlinks=False)
            return True
        except FileExistsError:
            return False
        except (NotImplementedError,AttributeError):
            pass
        except OSError as exc:
            if exc.errno not in _UNAVAILABLE:
                raise
    return _rename_noreplace(source,target)
