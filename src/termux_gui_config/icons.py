"""Shared Termux icon-pack discovery, bootstrap and bounded PNG rendering."""
from base64 import b64decode
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
import hashlib
import json
import os
import stat
import struct
import tempfile
import urllib.request
import zlib

from .verification import validate_png, ThumbnailError
from .errors import AcquisitionError
from .filetypes import bundled_catalog

from .appearance import (DEFAULT_PACK as PACK, LEGACY_PACK, NAME, gui_root,
                         initialize_dirs, shared_defaults, normalize_pack, publish_bytes, publish_new, sync_directory)
STAGE_MARKER="termux-gui-config icon staging v1\n"
ALIASES = {
    "directory": ("directory", "folder", "inode-directory"),
    "file": ("file", "unknown", "application-octet-stream", "text-x-generic"),
    "text": ("text", "description", "text-plain", "text-x-generic"),
    "code": ("code", "text-x-script", "text-x-python", "text-x-generic"),
    "image": ("image", "image-x-generic"),
    "video": ("video", "movie", "video-x-generic"),
    "audio": ("audio", "audio-x-generic"),
    "archive": ("archive", "package-x-generic", "application-zip"),
    "pdf": ("pdf", "application-pdf"),
    "config": ("config", "preferences-system", "text-x-generic"),
    "executable": ("executable", "application-x-executable", "utilities-terminal"),
}
def category(name, kind, catalog=None):
    if kind == "directory":
        return "directory"
    primary = (catalog or bundled_catalog()).primary(name)
    return "file" if primary == "unknown" else primary

@lru_cache(maxsize=1)
def bundled():
    return json.loads(files("termux_gui_config").joinpath("defaults","material-icons.json").read_text())

def _blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data, usedforsecurity=False).hexdigest()

def _checked_asset(role, data):
    asset=bundled()["assets"][role]
    if len(data)>256*1024 or _blob(data)!=asset["blob_sha"] or hashlib.sha256(data).hexdigest()!=asset["sha256"]:
        raise AcquisitionError("upstream icon integrity mismatch")
    validate_png(data,256)
    return data

def _read_png(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or not 0<s.st_size<=256*1024:
            raise ValueError("icon must be a bounded regular PNG")
        data=f.read(256*1024+1)
    if len(data)>256*1024:
        raise ValueError("icon too large")
    validate_png(data,512)
    return data

def _chunk(tag, data):
    body=tag+data
    return struct.pack(">I",len(data))+body+struct.pack(">I",zlib.crc32(body))

def _paeth(a,b,c):
    p=a+b-c
    pa,pb,pc=abs(p-a),abs(p-b),abs(p-c)
    return a if pa<=pb and pa<=pc else b if pb<=pc else c

@lru_cache(maxsize=64)
def tint_material(data, rgb):
    """Raster tint of the pinned Material PNGs, preserving their alpha masks."""
    w,h=validate_png(data,256)
    depth,kind,comp,filt,interlace=data[24:29]
    bpp={4:2,6:4,3:1}.get(kind)
    if depth!=8 or bpp is None or comp or filt or interlace:
        raise ValueError("unsupported material icon PNG")
    pos=8
    parts=[]
    transparency=b""
    while pos+12<=len(data):
        n=int.from_bytes(data[pos:pos+4],"big")
        tag=data[pos+4:pos+8]
        chunk=data[pos+8:pos+8+n]
        if tag==b"IDAT":
            parts.append(chunk)
        elif tag==b"tRNS":
            transparency=chunk
        pos+=n+12
    stride=w*bpp
    limit=(stride+1)*h
    dec=zlib.decompressobj()
    raw=dec.decompress(b"".join(parts),limit+1)
    if len(raw)!=limit or not dec.eof or dec.unused_data:
        raise ValueError("invalid icon pixel stream")
    prev=bytearray(stride)
    out=bytearray()
    for y in range(h):
        off=y*(stride+1)
        method=raw[off]
        row=bytearray(raw[off+1:off+1+stride])
        if method>4:
            raise ValueError("invalid PNG filter")
        if method:
            for i in range(stride):
                a=row[i-bpp] if i>=bpp else 0
                b=prev[i]
                c=prev[i-bpp] if i>=bpp else 0
                predictor=a if method==1 else b if method==2 else (a+b)//2 if method==3 else _paeth(a,b,c)
                row[i]=(row[i]+predictor)&255
        out.append(0)
        for i in range(0,stride,bpp):
            alpha=(transparency[row[i]] if row[i]<len(transparency) else 255) if kind==3 else row[i+bpp-1]
            out.extend((*rgb,alpha))
        prev=row
    return (b"\x89PNG\r\n\x1a\n"+_chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))
            +_chunk(b"IDAT",zlib.compress(out,6))+_chunk(b"IEND",b""))

class IconRegistry:
    def __init__(self, home=None):
        self.termux=Path(home or Path.home())/".termux"
        self.home=self.termux.parent
        self.root=gui_root(self.home)/"icons"
        self.legacy_root=self.termux/"icons"
        self.config=self.root.parent/"appearance.toml"

    def _bases(self, pack):
        if not isinstance(pack,str) or not NAME.fullmatch(pack):
            return ()
        pack=normalize_pack(pack)
        candidates=[self.root/pack,self.legacy_root/pack]
        if pack==PACK:
            candidates.extend((self.root/LEGACY_PACK,self.legacy_root/LEGACY_PACK))
        return tuple(base for base in candidates if base.is_dir() and not any(p.is_symlink() for p in (base,base.parent,base.parent.parent,self.termux)))

    def compatible_base(self,pack):
        return next((base for base in self._bases(pack) if self._find_in(base,"directory") and self._find_in(base,"file")),None)

    def _find(self,pack,role):
        base=self.compatible_base(pack)
        return self._find_in(base,role) if base is not None else None

    def _find_in(self,base,role):
        # Prefer the role-specific flat name, followed by common icon-theme aliases.
        for name in ALIASES.get(role,ALIASES["file"]):
            for sub in ("","96x96/places","96x96/mimetypes","64x64/places","64x64/mimetypes",
                        "48x48/places","48x48/mimetypes","places","mimetypes"):
                candidate=base/sub/(name+".png")
                try:
                    if not candidate.resolve().is_relative_to(base.resolve()):
                        continue
                    return _read_png(candidate)
                except (OSError,ValueError,ThumbnailError,RuntimeError):
                    continue
        return None

    def packs(self):
        names=set()
        for root in (self.root,self.legacy_root):
            if not root.is_dir() or any(p.is_symlink() for p in (root,root.parent,self.termux)):
                continue
            with os.scandir(root) as stream:
                for i,e in enumerate(stream):
                    if i>=256:
                        break
                    if NAME.fullmatch(e.name) and e.is_dir(follow_symlinks=False):
                        names.add(normalize_pack(e.name))
        return sorted(n for n in names if self.compatible_base(n) is not None)

    def configured(self):
        return shared_defaults(self.home).get("icon_pack")

    def selected(self, override=None):
        preferred=normalize_pack(override or self.configured())
        if preferred and self.compatible_base(preferred) is not None:
            return preferred
        choices=self.packs()
        return choices[0] if choices else PACK

    def _owned_default(self,target):
        """Only our pinned upstream metadata authorizes filling missing roles."""
        try:
            fd=os.open(target/"SOURCE.json",os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,"rb") as stream:
                info=os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size>65536 or info.st_uid!=os.getuid():
                    return False
                data=json.loads(stream.read(65537))
            upstream=bundled()
            return isinstance(data,dict) and all(data.get(k)==upstream[k] for k in ("upstream","revision","license"))
        except (OSError,ValueError,TypeError):
            return False

    def audit_default(self):
        """Compute current provenance from bytes, not historical role labels."""
        target=self.root/PACK
        if not target.is_dir() or target.is_symlink() or self.root.is_symlink():
            return None
        roles={}
        for role in bundled()["assets"]:
            path=target/(role+".png")
            if not os.path.lexists(path):
                roles[role]="missing"
                continue
            try:
                data=_read_png(path)
                try:
                    _checked_asset(role,data)
                    roles[role]="verified_upstream"
                except ValueError:
                    roles[role]="custom"
            except (OSError,ValueError):
                roles[role]="invalid"
        return {"owned_manifest":self._owned_default(target),"roles":roles}

    def _fill_owned_default(self):
        target=self.root/PACK
        audit=self.audit_default()
        if not audit or not audit["owned_manifest"]:
            return []
        recovered=[]
        for role,status in audit["roles"].items():
            if status=="missing":
                data=_checked_asset(role,b64decode(bundled()["assets"][role]["png"],validate=True))
                if publish_bytes(target/(role+".png"),data):
                    recovered.append(role)
        # Historical metadata is an installation record, never an assertion about
        # subsequently edited user assets. Audit is the current source of truth.
        return recovered

    def staging_report(self):
        """Bounded discovery of interrupted staging; never follow symlinks."""
        if not self.root.is_dir() or self.root.is_symlink():
            return []
        result=[]
        with os.scandir(self.root) as stream:
            for index,entry in enumerate(stream):
                if index>=1024:
                    break
                if not entry.name.startswith(".gui-icons-") or not entry.is_dir(follow_symlinks=False) or entry.stat(follow_symlinks=False).st_uid!=os.getuid():
                    continue
                path=Path(entry.path)
                marker=path/".owner"
                try:
                    fd=os.open(marker,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
                    with os.fdopen(fd,"rb") as f:
                        info=os.fstat(f.fileno())
                        owned=(stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
                               and f.read(128)==STAGE_MARKER.encode())
                except OSError:
                    owned=False
                result.append({"path":str(path),"owned":owned,"recoverable":owned and self._complete_stage(path)})
        return sorted(result,key=lambda entry:entry["path"])

    def _complete_stage(self,path):
        """Only publish complete, byte-verified upstream-only packs."""
        pack=path/PACK
        if pack.is_symlink() or not pack.is_dir() or pack.stat().st_uid!=os.getuid():
            return False
        expected={role+".png" for role in bundled()["assets"]}|{"SOURCE.json","LICENSE.txt"}
        try:
            from itertools import islice
            if {p.name for p in islice(pack.iterdir(),len(expected)+1)}!=expected or not self._owned_default(pack):
                return False
            for role in bundled()["assets"]:
                _checked_asset(role,_read_png(pack/(role+".png")))
            license_path=pack/"LICENSE.txt"
            if license_path.is_symlink() or not license_path.is_file():
                return False
            expected_license=files("termux_gui_config").joinpath("defaults","material-icons-LICENSE.txt").read_bytes()
            with license_path.open("rb") as stream:
                return stream.read(len(expected_license)+1)==expected_license
        except (OSError,ValueError,RuntimeError):
            return False

    def recover_staging(self):
        """Resume one fully verified interrupted publication; preserve unknown data."""
        target=self.root/PACK
        if os.path.lexists(target):
            return False
        for entry in self.staging_report():
            if not entry["recoverable"]:
                continue
            staging=Path(entry["path"])
            if os.path.lexists(target) or not self._complete_stage(staging):
                return False
            (staging/PACK).rename(target)
            sync_directory(self.root)
            # Only remove our exact marker and empty container. Unexpected files survive.
            try:
                (staging/".owner").unlink()
                staging.rmdir()
            except OSError:
                pass
            return True
        return False

    def install(self, *, download=True, force_default=False):
        # Preserve existing configuration, including unknown/future schemas.
        # This is a shared location; uninstall intentionally never removes it.
        initialize_dirs(self.home)
        from .appearance import private_directory
        private_directory(self.root)
        self.recover_staging()
        self._fill_owned_default()
        choices=self.packs()
        migrate=PACK in choices and not (self.root/PACK).exists()
        if not choices or migrate or (force_default and PACK not in choices):
            target=self.root/PACK
            if os.path.lexists(target):
                raise ValueError("existing incompatible fallback pack; not overwritten")
            with tempfile.TemporaryDirectory(prefix=".gui-icons-",dir=self.root) as tmp:
                publish_new(Path(tmp)/".owner",STAGE_MARKER)
                staging=Path(tmp)/PACK
                staging.mkdir()
                upstream=bundled()
                network=download and not migrate
                migrated_custom=[]
                for role,asset in upstream["assets"].items():
                    data=self._find(PACK,role) if migrate else None
                    if data is not None:
                        try:
                            _checked_asset(role,data)
                        except (ValueError,ThumbnailError):
                            migrated_custom.append(role)
                    if network:
                        url=f"https://raw.githubusercontent.com/{upstream['upstream']}/{upstream['revision']}/{asset['path']}"
                        try:
                            with urllib.request.urlopen(url,timeout=3) as response:
                                data=_checked_asset(role,response.read(256*1024+1))
                        except (OSError,ValueError,ThumbnailError):
                            data=None
                            network=False
                    if data is None:
                        data=_checked_asset(role,b64decode(asset["png"],validate=True))
                    (staging/(role+".png")).write_bytes(data)
                license_name="UPSTREAM-LICENSE.txt" if migrated_custom else "LICENSE.txt"
                (staging/license_name).write_text(files("termux_gui_config").joinpath("defaults","material-icons-LICENSE.txt").read_text())
                metadata={k:v for k,v in upstream.items() if k!="assets"}
                metadata["verified_upstream_roles"]=[r for r in upstream["assets"] if r not in migrated_custom]
                if migrated_custom:
                    metadata["legacy_custom_roles"]=migrated_custom
                    metadata["license_note"]="Upstream license applies only to verified upstream assets. Custom legacy assets retain their original terms and provenance; consult ~/.termux/icons."
                metadata["provenance_scope"]="Installation-time record; current bytes must be verified separately."
                (staging/"SOURCE.json").write_text(json.dumps(metadata,indent=2)+"\n")
                for item in staging.iterdir():
                    with item.open("rb") as stream:
                        os.fsync(stream.fileno())
                sync_directory(staging)
                # No replacement of existing populated directories.
                if os.path.lexists(target):
                    raise ValueError("icon pack appeared during installation; retry")
                staging.rename(target)
                sync_directory(self.root)
            choices=self.packs()
        choices=self.packs()
        try:
            preferred=self.configured()
        except (OSError,ValueError,RuntimeError):
            preferred=None
        return preferred if preferred in choices else (choices[0] if choices else PACK)

class IconRenderer:
    """Session-local bounded cache. Android scales PNGs to requested dp boxes."""
    def __init__(self, registry=None, pack=None, palette=None):
        self.registry=registry or IconRegistry()
        self.pack=self.registry.selected(pack)
        self.palette=palette or {}
        self._cache={}

    def get(self, role):
        if role not in ALIASES:
            role="file"
        if role in self._cache:
            return self._cache[role]
        data=self.registry._find(self.pack,role)
        material=False
        if data is not None and self.pack==PACK:
            try:
                _checked_asset(role,data)
                material=True
            except (ValueError,ThumbnailError):
                pass
        if data is None:
            data=_checked_asset(role,b64decode(bundled()["assets"][role]["png"],validate=True))
            material=True
        if material:
            role_color=self.palette.get("icon_"+role,self.palette.get("icon_file","#A1AAB8"))
            rgb=tuple(int(role_color[i:i+2],16) for i in (1,3,5))
            try:
                data=tint_material(data,rgb)
            except (ValueError,ThumbnailError,zlib.error):
                # Unmodified source remains a valid image.
                pass
        self._cache[role]=data
        return data
