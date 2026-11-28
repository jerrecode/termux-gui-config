"""Shared font resources, independent of Android native font rendering."""
from pathlib import Path, PurePosixPath
import json
import os
import stat
import tempfile
import struct
import hashlib
from importlib.resources import files, as_file
from .errors import AcquisitionError
from .publication import publish_staged

DEFAULT_FONT = "fonts/font.ttf"
MAX_FONT_BYTES = 32 * 1024 * 1024
FONT_SUFFIXES = frozenset((".ttf", ".otf", ".ttc"))
FONT_HEADERS = frozenset((b"\x00\x01\x00\x00", b"OTTO", b"ttcf", b"true"))


def validate_font(value):
    if value == "system":
        return value
    if not isinstance(value, str) or len(value) > 1024 or any(ord(c) < 32 for c in value) or "\\" in value:
        raise ValueError("invalid GUI font path")
    parts = value.split("/")
    if len(parts) < 2 or parts[0] != "fonts" or any(p in ("", ".", "..") for p in parts) or PurePosixPath(value).suffix.lower() not in FONT_SUFFIXES:
        raise ValueError("GUI font must be system or a path relative to gui/fonts/")
    return value


def shared_font(home=None):
    from .appearance import gui_root, read_toml
    root = gui_root(home)
    if root.is_symlink() or root.parent.is_symlink():
        raise ValueError("symlink shared GUI directory")
    config = root / "fonts.toml"
    if not os.path.lexists(config):
        return DEFAULT_FONT
    data = read_toml(config)
    if type(data.get("schema_version", 1)) is not int or data.get("schema_version", 1) != 1 :
        raise ValueError("unsupported GUI font configuration")
    table = data.get("fonts", {})
    if not isinstance(table, dict) :
        raise ValueError("invalid GUI font settings")
    return validate_font(table.get("default", DEFAULT_FONT))


def _font_link(root):
    target = root.parent / "fonts"
    link = root / "fonts"
    if root.is_symlink() or root.parent.is_symlink() or target.is_symlink():
        raise ValueError("unexpected symlink in shared font directories")
    if not link.is_symlink() or link.resolve(strict=False) != target.resolve(strict=False):
        raise ValueError("GUI fonts must link to ../fonts; existing entry preserved")
    return target


def _font_info(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 12 <= info.st_size <= MAX_FONT_BYTES:
            raise ValueError("not a bounded SFNT font file")
        header=os.read(fd,12)
        if header[:4] not in FONT_HEADERS:
            raise ValueError("invalid SFNT signature")
        if header[:4]==b"ttcf":
            count=int.from_bytes(header[8:12],"big")
            if not 1<=count<=1024 or 12+4*count>info.st_size:
                raise ValueError("invalid TTC directory")
            offsets=struct.unpack(">"+str(count)+"I",os.read(fd,4*count))
        else:
            offsets=(0,)
        for offset in offsets:
            if offset+12>info.st_size:
                raise ValueError("invalid SFNT offset")
            os.lseek(fd,offset,os.SEEK_SET)
            face=os.read(fd,12)
            count=int.from_bytes(face[4:6],"big")
            if face[:4] not in FONT_HEADERS-{b"ttcf"} or not 1<=count<=4096 or offset+12+16*count>info.st_size:
                raise ValueError("invalid SFNT table directory")
            directory=os.read(fd,16*count)
            if len(directory)!=16*count:
                raise ValueError("truncated SFNT table directory")
            for _,_,start,length in struct.iter_unpack(">4sIII",directory):
                if start+length>info.st_size:
                    raise ValueError("SFNT table outside file")
        return info.st_size
    finally:
        os.close(fd)


def resolve_font(value=None, home=None):
    """Return the selected readable font path; missing fonts raise, system returns None."""
    from .appearance import gui_root
    value = validate_font(shared_font(home) if value is None else value)
    if value == "system":
        return None
    root = gui_root(home)
    target = _font_link(root)
    path = root / value
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(target.resolve(strict=True)):
        raise ValueError("selected font escapes shared font directory")
    _font_info(resolved)
    return path


def _copy_font(source, target):
    # Stream to a bounded temporary file; publish only after verifying source metadata.
    source = Path(source).resolve(strict=True)
    temp, name = tempfile.mkstemp(prefix=".gui-font-", dir=target.parent)
    try:
        with os.fdopen(temp, "wb") as stream:
            fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                info = os.fstat(fd)
                header = os.read(fd, 4)
                if not stat.S_ISREG(info.st_mode) or not 12 <= info.st_size <= MAX_FONT_BYTES or header not in FONT_HEADERS:
                    raise ValueError("not a bounded SFNT font file")
                stream.write(header)
                copied = len(header)
                while copied < info.st_size:
                    part = os.read(fd, min(65536, info.st_size - copied))
                    if not part:
                        raise ValueError("font source shortened")
                    stream.write(part)
                    copied += len(part)
                after = os.fstat(fd)
                if (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns) != (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns):
                    raise ValueError("font source changed during read")
            finally:
                os.close(fd)
            stream.flush()
            os.fsync(stream.fileno())
        _font_info(name)
        if not publish_staged(name,target):
            return False
        from .appearance import sync_directory
        sync_directory(target.parent)
        return True
    finally:
        try:
            os.unlink(name)
        except FileNotFoundError:
            pass


def initialize_fonts(home=None, *, fallback_sources=None, bundled_fallback=True):
    """Create the canonical directory/link/config; never replace an existing entry."""
    from .appearance import initialize_dirs, private_directory, publish_new
    root = initialize_dirs(home)
    target = root.parent / "fonts"
    private_directory(target)
    link = root / "fonts"
    if not os.path.lexists(link):
        try:
            link.symlink_to("../fonts", target_is_directory=True)
        except FileExistsError:
            pass
    _font_link(root)
    default = target / "font.ttf"
    _recover_bundled_metadata(default)
    selected=shared_font(home)
    cfg=root/"fonts.toml"
    from .appearance import read_toml
    explicit=os.path.lexists(cfg) and "default" in read_toml(cfg).get("fonts",{})
    if not explicit and not font_report(DEFAULT_FONT,home)["available"]:
        for candidate in discover_fonts(home):
            from .bootstrap import edit_selection
            edit_selection(cfg,"fonts",{"default":candidate})
            return font_report(candidate,home)
    if selected=="system":
        return font_report(selected,home)
    try:
        resolve_font(selected,home)
    except (OSError,ValueError,RuntimeError):
        pass
    else:
        publish_new(root / "fonts.toml", "schema_version = 1\n[fonts]\ndefault = " + json.dumps(selected) + "\n")
        return font_report(selected,home)
    if not os.path.lexists(default) and (not explicit or selected==DEFAULT_FONT):
        if fallback_sources is None:
            fallback_sources = (Path("/system/fonts/Roboto-Regular.ttf"), Path("/system/fonts/Roboto.ttf"),
                                Path("/system/fonts/RobotoFlex-Regular.ttf"), Path("/system/fonts/NotoSans-Regular.ttf"),
                                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                                Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"))
        # The terminal's existing font is a seed only; later GUI changes do not change it.
        for source in (root.parent / "font.ttf", *fallback_sources):
            try:
                _copy_font(source, default)
            except (OSError, ValueError, RuntimeError):
                continue
            break
        if not os.path.lexists(default) and bundled_fallback:
            _install_bundled_font(default)
        # Local seed bytes may equal the pinned bundled font. Publish matching
        # provenance during this initialization, not during the next repair.
        _recover_bundled_metadata(default)
    from .bootstrap import edit_selection
    edit_selection(cfg,"fonts",{"default":DEFAULT_FONT})
    return font_report(shared_font(home), home)


def font_report(value=None, home=None):
    from .appearance import gui_root
    value = validate_font(shared_font(home) if value is None else value)
    report = {"requested": value, "path": None, "available": False,
              "native_effective": "system", "native_custom_font_supported": False}
    if value == "system":
        report["available"] = True
        return report
    report["path"] = str(gui_root(home) / value)
    try:
        resolve_font(value, home)
    except (OSError, ValueError, RuntimeError) as exc:
        report["error"] = str(exc)
    else:
        report["available"] = True
    return report

def discover_fonts(home=None):
    """Bounded discovery of regular font files, without following directory links."""
    from .appearance import gui_root
    root=gui_root(home)
    target=_font_link(root)
    result=[]
    visited=0
    for directory, dirs, names in os.walk(target,followlinks=False):
        rel=Path(directory).relative_to(target)
        dirs[:]=sorted(d for d in dirs if not (Path(directory)/d).is_symlink()) if len(rel.parts)<8 else []
        for name in sorted(names):
            visited+=1
            if visited>4096:
                return tuple(result)
            path=Path(directory)/name
            if path.suffix.lower() not in FONT_SUFFIXES or path.is_symlink():
                continue
            value="fonts/"+path.relative_to(target).as_posix()
            try:
                resolve_font(value,home)
            except (OSError,ValueError,RuntimeError):
                continue
            result.append(value)
        visited+=len(dirs)+1
        if visited>4096:
            break
    return tuple(sorted(result))

def _install_bundled_font(target):
    from .appearance import publish_new
    resources=files("termux_gui_config").joinpath("defaults")
    manifest=json.loads(resources.joinpath("Roboto-SOURCE.json").read_text())
    with as_file(resources.joinpath("Roboto-Regular.ttf")) as source:
        if _font_info(source)!=manifest["size"]:
            raise AcquisitionError("bundled font size mismatch")
        digest=hashlib.sha256()
        with source.open("rb") as stream:
            for chunk in iter(lambda:stream.read(65536),b""):
                digest.update(chunk)
        if digest.hexdigest()!=manifest["sha256"]:
            raise AcquisitionError("bundled font hash mismatch")
        _copy_font(source,target)
        _recover_bundled_metadata(target)

def _recover_bundled_metadata(target):
    """Restore absent sidecars only when current bytes equal the pinned font."""
    from .appearance import publish_new
    resources=files("termux_gui_config").joinpath("defaults")
    manifest=json.loads(resources.joinpath("Roboto-SOURCE.json").read_text())
    try:
        fd=os.open(target,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size!=manifest["size"]:
                return False
            data=stream.read(manifest["size"]+1)
        if hashlib.sha256(data).hexdigest()!=manifest["sha256"]:
            return False
    except OSError:
        return False
    publish_new(target.parent/"font.ttf.UPSTREAM-LICENSE.txt",resources.joinpath("Roboto-LICENSE.txt").read_text())
    publish_new(target.parent/"font.ttf.SOURCE.json",json.dumps(manifest,indent=2)+"\n")
    return True
