"""Immutable filename classification and independent union filters (not MIME probing)."""
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
import os
import re
import tomllib

GROUPS = {"media": ("image", "video", "audio")}
SPECIAL = frozenset((*GROUPS, "unknown"))
TYPE_NAME = re.compile(r"[a-z][a-z0-9_-]{0,63}")
EXT = re.compile(r"[a-z0-9_+~-]+(?:\.[a-z0-9_+~-]+)*")


def extension(value):
    if not isinstance(value, str):
        raise ValueError("extension must be a string")
    value = value.removeprefix(".").casefold()
    if len(value) > 128 or not EXT.fullmatch(value):
        raise ValueError("invalid filename extension: " + repr(value))
    return "." + value


def extensions(values):
    if not isinstance(values, (tuple, list)) or len(values) > 1024:
        raise ValueError("expected bounded extension list")
    return tuple(dict.fromkeys(extension(v) for v in values))


@dataclass(frozen=True, slots=True)
class Catalog:
    entries: tuple[tuple[str, tuple[str, ...]], ...]

    @classmethod
    def from_mapping(cls, mapping):
        if not isinstance(mapping, dict) or len(mapping) > 128:
            raise ValueError("invalid filetype table")
        entries = []
        for name, values in mapping.items():
            if not isinstance(name, str) or not TYPE_NAME.fullmatch(name) or name in SPECIAL:
                raise ValueError("invalid or reserved filetype: " + repr(name))
            if not isinstance(values, (tuple, list)):
                raise ValueError("filetype requires an extension list")
            entries.append((name, extensions(values)))
        if sum(len(v) for _, v in entries) > 4096:
            raise ValueError("too many mapped extensions")
        return cls(tuple(entries))

    def types(self, name):
        lower = name.casefold()
        return tuple(k for k, v in self.entries if v and lower.endswith(v)) or ("unknown",)

    def primary(self, name):
        """Stable display/icon preference for overlapping categories."""
        matched = self.types(name)
        for kind in ("image", "code", "video", "audio", "archive", "config",
                     "pdf", "text", "executable", "document"):
            if kind in matched:
                return kind
        return matched[0]

    def compile(self, types=(), suffixes=(), legacy=()):
        if not isinstance(types, (tuple, list)) or len(types) > 128:
            raise ValueError("expected bounded filetype list")
        mapping = dict(self.entries)
        selected = set(extensions(suffixes))
        unknown = False
        for kind in types:
            if not isinstance(kind, str):
                raise ValueError("filetype must be a string")
            kind = kind.casefold()
            if kind == "unknown":
                unknown = True
            elif kind in GROUPS:
                for member in GROUPS[kind]:
                    selected.update(mapping.get(member, ()))
            elif kind in mapping:
                selected.update(mapping[kind])
            else:
                raise ValueError("unknown filetype: " + kind)
        known = tuple(dict.fromkeys(e for _, v in self.entries for e in v)) if unknown else ()
        return FilenameFilter(bool(types or suffixes), tuple(sorted(selected)), unknown, known, extensions(legacy))


@dataclass(frozen=True, slots=True)
class FilenameFilter:
    restricted: bool = False
    suffixes: tuple[str, ...] = ()
    unknown: bool = False
    known: tuple[str, ...] = ()
    legacy: tuple[str, ...] = ()

    def matches(self, name):
        name = name.casefold()
        if self.legacy and not name.endswith(self.legacy):
            return False
        return not self.restricted or name.endswith(self.suffixes) or (self.unknown and not name.endswith(self.known))


@lru_cache(maxsize=1)
def bundled_catalog():
    data = tomllib.loads(files("termux_gui_config").joinpath("defaults", "filetypes.toml").read_text(encoding="utf-8"))
    return Catalog.from_mapping(data["filetypes"])


def load_catalog(home=None, config_home=None, *, app_id=None, explicit=None):
    from .appearance import gui_root, read_toml
    from .paths import Paths
    paths=Paths.discover(home)
    home=paths.home
    config_home=Path(config_home) if config_home is not None else paths.config
    mapping = dict(bundled_catalog().entries)
    root = gui_root(home)
    if root.is_symlink() or root.parent.is_symlink():
        raise ValueError("symlink shared GUI directory")
    paths = [root/"filetypes.toml"]
    if app_id is not None:
        if not isinstance(app_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", app_id):
            raise ValueError("invalid application id")
        if app_id == "termux-fswidgets":
            paths.append(config_home/"tfsw"/"filetypes.toml")
        paths.append(config_home/app_id/"filetypes.toml")
    if explicit is not None:
        paths.append(Path(explicit))
    for path in paths:
        if os.path.lexists(path):
            data = read_toml(path)
            if type(data.get("schema_version", 1)) is not int or data.get("schema_version", 1) != 1 or set(data)-{"schema_version", "filetypes"}:
                raise ValueError("unsupported filetype schema")
            mapping.update(dict(Catalog.from_mapping(data.get("filetypes", {})).entries))
    return Catalog.from_mapping(mapping)


def install_filetypes(home=None):
    from .appearance import initialize_dirs, publish_new
    root = initialize_dirs(home)
    return publish_new(root/"filetypes.toml", files("termux_gui_config").joinpath("defaults", "filetypes.toml").read_text(encoding="utf-8"))
