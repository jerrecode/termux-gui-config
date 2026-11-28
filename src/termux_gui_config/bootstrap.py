"""One coordinator for check, initialization and conservative repair."""
from pathlib import Path
import contextlib
import fcntl
import json
import os
import re
import stat
import tempfile
import tomllib
from .appearance import (gui_root, private_directory, install_palettes, bundled_palettes,
                         read_toml, palette, publish_new, shared_defaults)
from .fonts import initialize_fonts, shared_font, font_report, discover_fonts
from .icons import IconRegistry
from .filetypes import install_filetypes, load_catalog
from .paths import Paths
from .environment import environment
from .resolution import schema

def _entry(path):
    return os.path.lexists(path)

def _missing(path):
    if not _entry(path):
        raise ValueError("missing: "+str(path))

@contextlib.contextmanager
def _lock(paths):
    private_directory(paths.gui.parent)
    private_directory(paths.gui)
    fd=os.open(paths.gui/".bootstrap.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid():
            raise ValueError("unsafe bootstrap lock")
        fcntl.flock(fd,fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)

def _add_missing(path, table, defaults):
    """Fill absent simple selection keys, preserving all existing text.

    Complex TOML table layouts that cannot be edited safely are reported, not rewritten.
    """
    if not _entry(path):
        text="schema_version = 1\n["+table+"]\n"+"".join(k+" = "+json.dumps(v)+"\n" for k,v in defaults.items())
        publish_new(path,text)
    data=read_toml(path)
    schema(data)
    current=data.get(table,{})
    if not isinstance(current,dict):
        raise ValueError("selection must be a table: "+str(path))
    missing={k:v for k,v in defaults.items() if k not in current}
    if not missing:
        return
    with path.open("rb") as stream:
        original=stream.read(65537)
    if len(original)>65536 or tomllib.loads(original.decode("utf-8"))!=data:
        raise ValueError("configuration changed or oversized")
    text=original.decode("utf-8")
    header=re.search(r"(?m)^\s*\["+re.escape(table)+r"\][ \t]*(?:#[^\n]*)?$",text)
    additions="".join(k+" = "+json.dumps(v)+"\n" for k,v in missing.items())
    if header:
        updated=text[:header.end()]+"\n"+additions+text[header.end():]
    else:
        updated=text.rstrip()+"\n["+table+"]\n"+additions
    expected=dict(data)
    expected[table]={**current,**missing}
    if tomllib.loads(updated)!=expected:
        raise ValueError("cannot safely edit TOML; add missing selection manually")
    fd,name=tempfile.mkstemp(prefix=".selection-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            stream.write(updated)
            stream.flush()
            os.fsync(stream.fileno())
        if path.is_symlink() or path.stat().st_size!=len(original) or path.read_bytes()!=original:
            raise ValueError("configuration changed during repair")
        os.replace(name,path)
    finally:
        if os.path.lexists(name):
            os.unlink(name)

def _run(paths, mutate, offline):
    root=paths.gui
    home=paths.home
    stages={}
    def stage(name,action):
        try:
            detail=action()
            stages[name]={"status":"ok","detail":detail}
        except (OSError,ValueError,RuntimeError) as exc:
            stages[name]={"status":"error","error":str(exc)}
    def dirs():
        for p in (root.parent,root,root/"palettes",root/"icons"):
            if mutate:
                private_directory(p)
            else:
                if not p.is_dir() or p.is_symlink() or p.stat().st_uid!=os.getuid():
                    raise ValueError("missing or unsafe directory: "+str(p))
        return str(root)
    stage("directories",dirs)
    if stages["directories"]["status"]!="ok":
        return _report(stages,mutate,offline)
    def palettes():
        if mutate:
            install_palettes(home)
        for name in bundled_palettes():
            _missing(root/"palettes"/(name+".toml"))
            palette(name,home)
        return sorted(bundled_palettes())
    stage("palettes",palettes)
    registry=IconRegistry(home)
    def icons():
        if mutate:
            # Prefer verified bundled bytes; no network is needed for these assets.
            registry.install(download=False)
        packs=registry.packs()
        if not packs:
            raise ValueError("no compatible icon packs")
        return packs
    stage("icons",icons)
    def selection():
        if mutate:
            selected=registry.selected()
            _add_missing(root/"appearance.toml","appearance",{"palette":"oled-blue","icon_pack":selected})
        _missing(root/"appearance.toml")
        raw=read_toml(root/"appearance.toml")
        schema(raw)
        table=raw.get("appearance",{})
        if not isinstance(table,dict) or not {"palette","icon_pack"}<=table.keys():
            raise ValueError("missing appearance selection")
        selected=shared_defaults(home)
        palette(selected["palette"],home)
        if selected["icon_pack"] not in registry.packs():
            raise ValueError("requested icon pack unavailable; selection preserved")
        return selected
    stage("appearance",selection)
    def fonts():
        if mutate:
            initialize_fonts(home)
            choices=discover_fonts(home)
            default="fonts/font.ttf" if "fonts/font.ttf" in choices else (choices[0] if choices else "fonts/font.ttf")
            _add_missing(root/"fonts.toml","fonts",{"default":default})
        _missing(root/"fonts.toml")
        raw=read_toml(root/"fonts.toml")
        schema(raw)
        if not isinstance(raw.get("fonts"),dict) or "default" not in raw["fonts"]:
            raise ValueError("missing font selection")
        if not (root/"fonts").is_symlink() or (root/"fonts").resolve()!=paths.font_store.resolve() or paths.font_store.is_symlink() or not paths.font_store.is_dir():
            raise ValueError("missing or conflicting canonical font directory link")
        report=font_report(shared_font(home),home)
        if not report["available"]:
            raise ValueError(report.get("error","font missing"))
        return report
    stage("fonts",fonts)
    def filetypes():
        if mutate:
            install_filetypes(home)
        _missing(root/"filetypes.toml")
        return list(dict(load_catalog(home,paths.config).entries))
    stage("filetypes",filetypes)
    stage("environment",lambda: environment(paths,mutate=mutate))
    return _report(stages,mutate,offline)

def _report(stages,mutate,offline):
    failed=any(v["status"]=="error" for v in stages.values())
    return {"schema_version":1,"ok":not failed,"mode":"repair" if mutate else "check",
            "offline":offline,"stages":stages,"exit_code":(7 if mutate else 1) if failed else 0}

def check(*,home=None,repair=False,offline=False,dry_run=False):
    paths=Paths.discover(home)
    if not repair or dry_run:
        return _run(paths,False,offline)
    try:
        with _lock(paths):
            return _run(paths,True,offline)
    except (OSError,ValueError,RuntimeError) as exc:
        return _report({"lock":{"status":"error","error":str(exc)}},True,offline)

def initialize(*,home=None,offline=False,dry_run=False):
    return check(home=home,repair=True,offline=offline,dry_run=dry_run)

repair=initialize
