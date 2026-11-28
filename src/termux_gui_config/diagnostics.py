"""Read-only capability detection; no dependency installation."""
import importlib.util
import os
import platform
import shutil
import sys
from .bootstrap import check
from .paths import Paths

def capabilities():
    prefix=os.environ.get("PREFIX","")
    termux=bool(os.environ.get("TERMUX_VERSION") or "/com.termux/" in prefix)
    return {"platform":platform.system(),"architecture":platform.machine(),
            "termux_detected":termux,"python":platform.python_version(),
            "python_supported":sys.version_info>=(3,11),
            "tools":{name:shutil.which(name) for name in ("bash","sh","git","pkg","go","rustc","node","cc","termux-info")},
            "python_modules":{name:importlib.util.find_spec(name) is not None for name in ("pip","setuptools","wheel","build","tomlkit","termuxgui")},
            "python_hardlink_api":callable(getattr(os,"link",None)),
            "native_custom_font_support":"not established",
            "android_system_palette_support":False}

def doctor(*,home=None,offline=False):
    result=check(home=home,offline=offline)
    result["capabilities"]=capabilities()
    paths=Paths.discover(home)
    result["paths"]=paths.exports()
    from .lifecycle import installation_report
    try:
        result["installation"]=installation_report(paths)
        if result["installation"]["status"] in ("recovery_required","damaged"):
            result["ok"]=False
            result["exit_code"]=1
    except (OSError,ValueError,RuntimeError) as exc:
        result["installation"]={"status":"error","error":str(exc)}
        result["ok"]=False
        result["exit_code"]=1
    return result
