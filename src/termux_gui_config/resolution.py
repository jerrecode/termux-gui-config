"""Read-only configuration resolution, with per-key source provenance."""
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from collections.abc import Mapping
import os
from .appearance import NAME, read_toml, palette, bundled_palettes, normalize_pack
from .fonts import validate_font, font_report, discover_fonts
from .icons import IconRegistry, PACK
from .filetypes import Catalog, load_catalog
from .paths import Paths

@dataclass(frozen=True, slots=True)
class Snapshot:
    palette: str
    icon_pack: str
    font: str
    colors: Mapping
    font_resource: Mapping
    filetypes: Catalog
    requested: Mapping
    provenance: Mapping
    diagnostics: tuple[str, ...]

    def as_dict(self):
        return {"schema_version":1,"palette": self.palette, "icon_pack": self.icon_pack, "font": self.font,
                "appearance": {"palette":self.palette,"icon_pack":self.icon_pack,"font":self.font},
                "fonts":{"default":self.font},
                "colors": dict(self.colors), "font_resource": dict(self.font_resource),
                "filetypes": dict(self.filetypes.entries), "requested": dict(self.requested),
                "provenance": dict(self.provenance), "diagnostics": list(self.diagnostics)}

def schema(data):
    if not isinstance(data, dict) or type(data.get("schema_version",1)) is not int or data.get("schema_version",1)!=1:
        raise ValueError("unsupported configuration schema")

def resolve(app_id=None, *, home=None, config=None, overrides=None, catalogue=None):
    paths = Paths.discover(home)
    root = paths.gui
    if any(p.is_symlink() for p in (root,root.parent)):
        raise ValueError("unexpected shared GUI directory symlink")
    if app_id is not None and (not isinstance(app_id,str) or not NAME.fullmatch(app_id)):
        raise ValueError("invalid application id")
    values = {"palette":"oled-blue","icon_pack":PACK,"font":"fonts/font.ttf"}
    provenance = dict.fromkeys(values,"packaged")
    diagnostics = []
    def merge(data, source, kind="appearance", *, font_only=False):
        schema(data)
        table = data.get(kind,{})
        if not isinstance(table,dict):
            raise ValueError(f"{source}: {kind} must be a table")
        table = dict(table)
        if kind=="fonts":
            table={"font":table["default"]} if "default" in table else {}
        if kind=="appearance" and app_id=="termux-fswidgets":
            browser=data.get("browser",{})
            if isinstance(browser,dict) and "icon_pack" in browser:
                table.setdefault("icon_pack",browser["icon_pack"])
        for k in values.keys() & table.keys():
            if font_only and k != "font":
                continue
            v=table[k]
            if not isinstance(v,str):
                raise ValueError(f"{source}: {k} must be a string")
            if k=="icon_pack" and not v and app_id=="termux-fswidgets":
                continue
            values[k]=v
            provenance[k]=str(source)
    def merge_application(path, *, font_only=False):
        data = read_toml(path)
        # Match the consumer's per-file ordering: fonts.default wins over
        # appearance.font in the same file, while omitted keys inherit.
        merge(data, path, font_only=font_only)
        merge(data, path, "fonts")

    legacy=root.parent/"icons.toml"
    if os.path.lexists(legacy):
        try:
            data=read_toml(legacy)
            schema(data)
            table=data.get("icons",{})
            if not isinstance(table,dict):
                raise ValueError("legacy icons must be a table")
            if "pack" in table:
                merge({"appearance":{"icon_pack":table["pack"]}},legacy)
        except (OSError,ValueError,RuntimeError) as exc:
            diagnostics.append(f"legacy icons config ignored: {exc}")
    for path,kind in ((root/"appearance.toml","appearance"),(root/"fonts.toml","fonts")):
        if os.path.lexists(path):
            merge(read_toml(path),path,kind)
    if app_id:
        dirs=[paths.config/app_id]
        if app_id=="termux-fswidgets":
            dirs.insert(0,paths.config/"tfsw")
        for d in dirs:
            for p in (d/"config.toml",d/"appearance.toml",d/"fonts.toml"):
                if os.path.lexists(p):
                    merge_application(p, font_only=p.name == "fonts.toml")
    if config is not None:
        merge_application(Path(config))
    if overrides is not None:
        merge({"appearance":dict(overrides)},"caller")
    requested=dict(values)
    name=values["palette"]
    try:
        colors=palette(name,paths.home)
        effective_palette="graphite" if name=="system" else name
    except (OSError,ValueError,RuntimeError) as exc:
        diagnostics.append(f"palette {name!r}: {exc}")
        effective_palette="oled-blue"
        colors=bundled_palettes()[effective_palette]
    pack=normalize_pack(values["icon_pack"])
    registry=IconRegistry(paths.home)
    choices=registry.packs()
    if pack not in choices:
        if provenance["icon_pack"]!="packaged":
            diagnostics.append(f"icon pack {pack!r} unavailable")
        pack=choices[0] if choices else PACK
    font=values["font"]
    try:
        validate_font(font)
        report=font_report(font,paths.home)
    except (OSError,ValueError,RuntimeError) as exc:
        report={"requested":font,"path":None,"available":False,"native_effective":"system",
                "native_custom_font_supported":False,"error":str(exc)}
    if not report["available"]:
        diagnostics.append("font unavailable: "+str(report.get("error","unknown reason")))
        font="system"
        try:
            candidates=("fonts/font.ttf",)+discover_fonts(paths.home)
        except (OSError,ValueError,RuntimeError):
            candidates=("fonts/font.ttf",)
        for candidate in dict.fromkeys(candidates):
            fallback=font_report(candidate,paths.home)
            if fallback["available"]:
                font=candidate
                report["resolved_path"]=fallback["path"]
                break
        report["fallback_reason"]=report.get("error","requested font unavailable")
    report["effective"]=font
    report.setdefault("resolved_path",report["path"] if report["available"] else None)
    report["renderer_fallback_reason"]="Native arbitrary font-file setter not established" if font!="system" else None
    cat=load_catalog(paths.home,paths.config,app_id=app_id,explicit=catalogue)
    return Snapshot(effective_palette,pack,font,MappingProxyType(dict(colors)),
                    MappingProxyType(report),cat,MappingProxyType(requested),
                    MappingProxyType(provenance),tuple(diagnostics))
