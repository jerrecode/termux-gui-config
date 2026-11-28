"""Application-neutral Termux GUI appearance convention, schema version 1."""
from pathlib import Path
from importlib.resources import files
import json
import os
import re
import stat
import tempfile
import tomllib
from .publication import publish_staged

NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
DEFAULT_PALETTE="oled-blue"
DEFAULT_PACK="material-design"
LEGACY_PACK="material-tfsw"
MAX_TOML=65536

def gui_root(home=None):
    return Path(home or Path.home())/".termux"/"gui"

def read_toml(path):
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>MAX_TOML:
            raise ValueError("appearance config must be a bounded regular file: "+str(path))
        data=stream.read(MAX_TOML+1)
    if len(data)>MAX_TOML:
        raise ValueError("appearance config too large")
    return tomllib.loads(data.decode("utf-8"))

def private_directory(path):
    path=Path(path)
    if path.is_symlink():
        raise ValueError("refusing symlink appearance directory: "+str(path))
    path.mkdir(mode=0o700,exist_ok=True)
    if not path.is_dir() or path.stat().st_uid!=os.getuid():
        raise ValueError("appearance directory is not user-owned: "+str(path))

def initialize_dirs(home=None):
    root=gui_root(home)
    for d in (root.parent,root):
        private_directory(d)
    return root

def publish_new(path, text):
    """Publish complete text without replacing an existing user file."""
    return publish_bytes(path,text.encode("utf-8"))

def sync_directory(path):
    """Persist directory entries on filesystems that support directory fsync."""
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def publish_bytes(path, data):
    """Publish complete bytes atomically without clobbering existing entries."""
    path=Path(path)
    fd,tmp=tempfile.mkstemp(prefix=".appearance-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if not publish_staged(tmp,path):
            return False
        sync_directory(path.parent)
        return True
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass

def normalize_pack(name):
    return DEFAULT_PACK if name==LEGACY_PACK else name

def shared_defaults(home=None):
    """Legacy icon selection is read only when the new key is absent."""
    root=gui_root(home)
    result={}
    legacy=root.parent/"icons.toml"
    if not root.parent.is_symlink() and legacy.is_file() and not legacy.is_symlink():
        try:
            name=read_toml(legacy).get("icons",{}).get("pack")
            if isinstance(name,str) and NAME.fullmatch(name):
                result["icon_pack"]=normalize_pack(name)
        except (OSError,ValueError,AttributeError):
            pass
    path=root/"appearance.toml"
    if root.is_symlink() or root.parent.is_symlink():
        raise ValueError("symlink shared GUI directory")
    if os.path.lexists(path):
        data=read_toml(path)
        if type(data.get("schema_version",1)) is not int or data.get("schema_version",1)!=1:
            raise ValueError("unsupported shared appearance schema")
        table=data.get("appearance",{})
        if not isinstance(table,dict):
            raise ValueError("appearance must be a table")
        for key in ("palette","icon_pack"):
            if key in table:
                value=table[key]
                if not isinstance(value,str) or not NAME.fullmatch(value):
                    raise ValueError("invalid shared appearance "+key)
                result[key]=normalize_pack(value) if key=="icon_pack" else value
    return result

def bundled_palettes():
    return tomllib.loads(files("termux_gui_config").joinpath("defaults","default-palettes.toml").read_text(encoding="utf-8"))["palettes"]

def validate_palette(values):
    if not isinstance(values,dict) or not set(bundled_palettes()[DEFAULT_PALETTE]).issubset(values) or len(values)>256:
        raise ValueError("palette must define all semantic color tokens")
    if any(not isinstance(k,str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,79}",k) or not isinstance(v,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",v) for k,v in values.items()):
        raise ValueError("invalid palette color")
    return dict(values)

def palette(name=None,home=None):
    if name is None:
        name=shared_defaults(home).get("palette",DEFAULT_PALETTE)
    if name=="system":
        name="graphite"
    if not isinstance(name,str) or not NAME.fullmatch(name):
        raise ValueError("invalid palette name")
    root=gui_root(home)
    directory=root/"palettes"
    path=directory/(name+".toml")
    if any(p.is_symlink() for p in (root.parent,root,directory)):
        raise ValueError("symlink shared palette directory")
    if os.path.lexists(path):
        data=read_toml(path)
        if type(data.get("schema_version",1)) is not int or data.get("schema_version",1)!=1:
            raise ValueError("unsupported palette schema")
        return validate_palette(data.get("colors"))
    entries=bundled_palettes()
    if name not in entries:
        raise ValueError("unknown palette: "+name)
    return validate_palette(entries[name])

def palette_names(home=None):
    names=set(bundled_palettes())
    directory=gui_root(home)/"palettes"
    if directory.is_dir() and not any(p.is_symlink() for p in (directory,directory.parent,directory.parent.parent)):
        with os.scandir(directory) as stream:
            for i,e in enumerate(stream):
                if i>=256:
                    break
                p=Path(e.name)
                if p.suffix==".toml" and p.stem!="system" and NAME.fullmatch(p.stem) and e.is_file(follow_symlinks=False):
                    names.add(p.stem)
    return sorted(names)

def install_palettes(home=None):
    root=initialize_dirs(home)
    private_directory(root/"palettes")
    for name,colors in bundled_palettes().items():
        text='schema_version = 1\n[colors]\n'+"".join(k+" = "+json.dumps(v)+"\n" for k,v in colors.items())
        publish_new(root/"palettes"/(name+".toml"),text)
    return root

def initialize_selection(home=None, icon_pack=None):
    root=initialize_dirs(home)
    chosen=shared_defaults(home)
    chosen.setdefault("palette",DEFAULT_PALETTE)
    # Registry supplies a compatible choice; stale legacy choices must not
    # initialize a new file with a nonexistent pack. Never edit existing files.
    if icon_pack is not None:
        if not isinstance(icon_pack,str) or not NAME.fullmatch(icon_pack):
            raise ValueError("invalid icon pack name")
        chosen["icon_pack"]=normalize_pack(icon_pack)
    else:
        chosen.setdefault("icon_pack",DEFAULT_PACK)
    text='schema_version = 1\n[appearance]\npalette = '+json.dumps(chosen["palette"])+'\nicon_pack = '+json.dumps(chosen["icon_pack"])+'\n'
    publish_new(root/"appearance.toml",text)
    return shared_defaults(home)

def contrast_ratio(a,b):
    """WCAG relative luminance contrast ratio for two #RRGGBB values."""
    def luminance(c):
        if not isinstance(c,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",c):
            raise ValueError("expected #RRGGBB")
        srgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
        lin=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in srgb]
        return sum(x*y for x,y in zip(lin,(0.2126,0.7152,0.0722)))
    x,y=sorted((luminance(a),luminance(b)))
    return (y+0.05)/(x+0.05)

def contrast_report(colors):
    pairs=(("text_primary","background"),("text_primary","surface"),
           ("text_secondary","background"),("text_secondary","surface"),
           ("text_on_accent","accent_primary"))
    return [{"foreground":a,"background":b,"ratio":round(contrast_ratio(colors[a],colors[b]),3),
             "normal_text_aa":contrast_ratio(colors[a],colors[b])>=4.5} for a,b in pairs]
