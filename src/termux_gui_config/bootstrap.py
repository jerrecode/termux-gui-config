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
from .errors import error_code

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

def edit_selection(path, table, defaults, *, overwrite=False):
    """Edit a simple TOML selection without rewriting unrelated content.

    Complex table layouts are rejected unless the proposed edit parses to
    exactly the expected data. Explicit changes are backed up.
    """
    from .environment import _read_owned, _replace
    if not _entry(path):
        text="schema_version = 1\n["+table+"]\n"+"".join(k+" = "+json.dumps(v)+"\n" for k,v in defaults.items())
        if publish_new(path,text):
            return True
    data=read_toml(path)
    schema(data)
    current=data.get(table,{})
    if not isinstance(current,dict):
        raise ValueError("selection must be a table: "+str(path))
    changes={k:v for k,v in defaults.items() if k not in current or (overwrite and current[k]!=v)}
    if not changes:
        return False
    original,mode=_read_owned(path)
    if len(original.encode("utf-8"))>65536 or tomllib.loads(original)!=data:
        raise ValueError("configuration changed or oversized")
    updated=original
    # Replace existing simple assignments only inside the exact table.
    for key,value in changes.items():
        if key not in current:
            continue
        header=re.search(r"(?m)^[ \t]*\["+re.escape(table)+r"\][ \t]*(?:#[^\n]*)?$",updated)
        if not header:
            raise ValueError("complex TOML selection; edit manually")
        next_header=re.search(r"(?m)^[ \t]*\[",updated[header.end():])
        end=header.end()+next_header.start() if next_header else len(updated)
        section=updated[header.end():end]
        # Simple scalar assignments: preserve comments on string values.
        pattern=r'(?m)^([ \t]*'+re.escape(key)+r'[ \t]*=[ \t]*)(?:"(?:[^"\\\n]|\\.)*"|\'[^\'\n]*\'|[^#\n]+?)([ \t]*(?:#[^\n]*)?)$'
        matches=list(re.finditer(pattern,section))
        if len(matches)!=1:
            raise ValueError("complex TOML selection; edit manually")
        m=matches[0]
        replacement=m.group(1)+json.dumps(value)+m.group(2)
        updated=updated[:header.end()]+section[:m.start()]+replacement+section[m.end():]+updated[end:]
    missing={k:v for k,v in changes.items() if k not in current}
    if missing:
        header=re.search(r"(?m)^[ \t]*\["+re.escape(table)+r"\][ \t]*(?:#[^\n]*)?$",updated)
        additions="".join(k+" = "+json.dumps(v)+"\n" for k,v in missing.items())
        if header:
            updated=updated[:header.end()]+"\n"+additions+updated[header.end():]
        else:
            updated=updated.rstrip()+"\n["+table+"]\n"+additions
    expected=dict(data)
    expected[table]={**current,**changes}
    if tomllib.loads(updated)!=expected:
        raise ValueError("cannot safely edit TOML; update the selection manually")
    return _replace(path,original,updated,mode,backup=overwrite)

def _add_missing(path,table,defaults):
    return edit_selection(path,table,defaults)

def select_resource(family,value,*,home=None,dry_run=False):
    from .fonts import validate_font, resolve_font
    from .appearance import normalize_pack
    paths=Paths.discover(home)
    def validate():
        if family=="palettes":
            palette(value,paths.home)
            return paths.gui/"appearance.toml","appearance","palette",value
        if family=="icons":
            pack=normalize_pack(value)
            if pack not in IconRegistry(paths.home).packs():
                raise ValueError("icon pack unavailable")
            return paths.gui/"appearance.toml","appearance","icon_pack",pack
        if family=="fonts":
            validate_font(value)
            resolve_font(value,paths.home)
            return paths.gui/"fonts.toml","fonts","default",value
        raise ValueError("unknown resource family")
    if dry_run:
        validate()
        return {"selected":value,"dry_run":True}
    with _lock(paths):
        path,table,key,selected=validate()
        changed=edit_selection(path,table,{key:selected},overwrite=True)
    return {"selected":selected,"changed":changed}

def install_defaults(family,*,home=None,offline=False,dry_run=False):
    paths=Paths.discover(home)
    if dry_run:
        return {"family":family,"dry_run":True}
    with _lock(paths):
        if family=="palettes":
            install_palettes(paths.home)
            return {"palettes":sorted(bundled_palettes())}
        if family=="icons":
            registry=IconRegistry(paths.home)
            registry.install(download=not offline,force_default=True)
            return {"packs":registry.packs()}
        if family=="fonts":
            return initialize_fonts(paths.home)
        raise ValueError("unknown resource family")

def _run(paths, mutate, offline, fix_selections=False):
    root=paths.gui
    home=paths.home
    stages={}
    def stage(name,action):
        try:
            detail=action()
            stages[name]={"status":"ok","detail":detail}
            if name=="icons" and not detail["packs"]:
                stages[name].update(status="error",error="no compatible icon packs",remediation="Run repair to install or recover a compatible pack.")
            elif name=="icons" and detail.get("default_audit") and detail["default_audit"]["owned_manifest"]:
                roles=detail["default_audit"]["roles"]
                if any(v in ("missing","invalid") for v in roles.values()):
                    stages[name].update(status="error",error="owned default icon roles missing or invalid",remediation="Repair missing roles; manually inspect invalid existing files.")
        except (OSError,ValueError,RuntimeError) as exc:
            stages[name]={"status":"error","error":str(exc),"error_code":error_code(exc),"remediation":"Inspect the named resource; existing entries are preserved."}
    def dirs():
        for p in (root.parent,root):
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
        if (root/"palettes").is_symlink() or not (root/"palettes").is_dir():
            raise ValueError("missing or unsafe palette directory")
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
        if registry.root.is_symlink() or not registry.root.is_dir():
            raise ValueError("missing or unsafe icon directory")
        packs=registry.packs()
        audit=registry.audit_default()
        return {"packs":packs,"default_audit":audit,"staging":registry.staging_report()}
    stage("icons",icons)
    def selection():
        if mutate:
            raw=read_toml(root/"appearance.toml") if _entry(root/"appearance.toml") else {}
            schema(raw)
            table=raw.get("appearance",{})
            if not isinstance(table,dict):
                raise ValueError("appearance must be a table")
            choices=registry.packs()
            selected=table.get("icon_pack")
            if selected is None:
                try:
                    selected=registry.configured()
                except (OSError,ValueError,RuntimeError):
                    selected=None
                if selected not in choices:
                    selected=choices[0] if choices else "material-design"
            _add_missing(root/"appearance.toml","appearance",{"palette":"oled-blue","icon_pack":selected})
        _missing(root/"appearance.toml")
        raw=read_toml(root/"appearance.toml")
        schema(raw)
        table=raw.get("appearance",{})
        if not isinstance(table,dict) or not {"palette","icon_pack"}<=table.keys():
            raise ValueError("missing appearance selection")
        if fix_selections:
            from .appearance import normalize_pack
            changes={}
            try:
                palette(table["palette"],home)
            except (OSError,ValueError,RuntimeError):
                # A corrupted on-disk fallback is not a valid persisted choice.
                for name in ("oled-blue",*sorted(bundled_palettes())):
                    try:
                        palette(name,home)
                        changes["palette"]=name
                        break
                    except (OSError,ValueError,RuntimeError):
                        continue
            choices=registry.packs()
            if normalize_pack(table["icon_pack"]) not in choices and choices:
                changes["icon_pack"]=choices[0]
            if changes:
                edit_selection(root/"appearance.toml","appearance",changes,overwrite=True)
        selected=shared_defaults(home)
        palette(selected["palette"],home)
        if selected["icon_pack"] not in registry.packs():
            raise ValueError("requested icon pack unavailable; selection preserved")
        return selected
    stage("appearance",selection)
    def fonts():
        if mutate:
            try:
                initialize_fonts(home)
            except (OSError,ValueError,RuntimeError):
                if not fix_selections:
                    raise
                # Only a valid schema/table and valid directory alias permit editing.
                raw=read_toml(root/"fonts.toml")
                schema(raw)
                choices=discover_fonts(home)
                if not isinstance(raw.get("fonts"),dict):
                    raise ValueError("fonts must be a table")
                edit_selection(root/"fonts.toml","fonts",{"default":"fonts/font.ttf" if "fonts/font.ttf" in choices else choices[0] if choices else "system"},overwrite=True)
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
        if not report["available"] and fix_selections:
            choices=discover_fonts(home)
            default="fonts/font.ttf" if "fonts/font.ttf" in choices else choices[0] if choices else "system"
            edit_selection(root/"fonts.toml","fonts",{"default":default},overwrite=True)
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

def check(*,home=None,repair=False,offline=False,dry_run=False,fix_selections=False):
    paths=Paths.discover(home)
    if fix_selections and not repair:
        raise ValueError("fix_selections requires repair")
    if not repair or dry_run:
        return _run(paths,False,offline)
    try:
        with _lock(paths):
            return _run(paths,True,offline,fix_selections)
    except (OSError,ValueError,RuntimeError) as exc:
        return _report({"lock":{"status":"error","error":str(exc),"error_code":error_code(exc)}},True,offline)

def initialize(*,home=None,offline=False,dry_run=False,fix_selections=False):
    return check(home=home,repair=True,offline=offline,dry_run=dry_run,fix_selections=fix_selections)

repair=initialize
