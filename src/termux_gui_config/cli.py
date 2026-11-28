"""CLI and versioned JSON interface."""
import argparse
import json
import shlex
import sys
from . import __version__, resolve, check
from .paths import Paths
from .appearance import palette, palette_names, contrast_report
from .icons import IconRegistry
from .fonts import font_report, discover_fonts, resolve_font
from .filetypes import load_catalog
from .bootstrap import select_resource, install_defaults
from .errors import error_code

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("update","uninstall","rollback"):
        from .lifecycle import main as lifecycle_main
        return lifecycle_main(argv)
    p=argparse.ArgumentParser(prog="termux-gui-config")
    p.add_argument("--version",action="version",version=__version__)
    subs=p.add_subparsers(dest="command",required=True)
    def common(q):
        q.add_argument("--json",action="store_true")
        q.add_argument("--offline",action="store_true")
        q.add_argument("--dry-run",action="store_true")
        q.add_argument("--app")
        q.add_argument("--config")
        return q
    for name in ("check","init","repair","doctor","status"):
        q=common(subs.add_parser(name))
        if name=="check":
            q.add_argument("--repair",action="store_true")
        if name in ("check","repair","init"):
            q.add_argument("--fix-selections",action="store_true",help="Explicitly replace unavailable selections with backed-up valid alternatives")
    for name in ("paths","version"):
        common(subs.add_parser(name))
    q=common(subs.add_parser("env"))
    q.add_argument("--shell",choices=["bash"])
    for group, commands in {"config":("show","validate","get","resolve"),
                            "palettes":("list","show","validate","selected","select","install-defaults"),
                            "icons":("list","show","validate","selected","select","resolve","install-defaults"),
                            "fonts":("list","selected","resolve","select","validate","init"),
                            "filetypes":("list","show","classify","match","validate")}.items():
        q=subs.add_parser(group)
        sub=q.add_subparsers(dest="action",required=True)
        for cmd in commands:
            a=common(sub.add_parser(cmd))
            if (group in ("palettes","icons","fonts") and cmd in ("show","validate","select")) or (cmd=="show" and group=="filetypes") or cmd in ("get","classify","match") or (group=="icons" and cmd=="resolve"):
                a.add_argument("value")
            if group=="palettes" and cmd=="validate":
                a.add_argument("--contrast",action="store_true")
            if group=="filetypes" and cmd=="match":
                a.add_argument("--type",action="append",default=[])
                a.add_argument("--extension",action="append",default=[])
    a=p.parse_args(argv)
    code=0
    try:
        if a.command=="doctor":
            from .diagnostics import doctor
            result=doctor(offline=a.offline)
            code=result["exit_code"]
        elif a.command in ("check","init","repair","status"):
            result=check(repair=a.command in ("init","repair") or getattr(a,"repair",False),
                         offline=a.offline,dry_run=a.dry_run,fix_selections=getattr(a,"fix_selections",False))
            code=result["exit_code"]
        elif a.command=="version":
            result={"version":__version__}
        elif a.command in ("paths","env"):
            result=Paths.discover().exports()
            if getattr(a,"shell",None):
                from .environment import shell_exports
                print(shell_exports(Paths.discover()),end="")
                return 0
        elif a.command=="config":
            result=resolve(a.app,config=a.config).as_dict()
            if a.action=="get":
                for key in a.value.split("."):
                    result=result[key]
            elif a.action=="validate" and result["diagnostics"]:
                code=1
        elif a.command in ("palettes","icons","fonts") and a.action=="select":
            if a.app or a.config:
                raise ValueError("select changes shared configuration only; edit application overrides directly")
            result=select_resource(a.command,a.value,dry_run=a.dry_run)
        elif a.command in ("palettes","icons","fonts") and a.action in ("install-defaults","init"):
            result=install_defaults(a.command,offline=a.offline,dry_run=a.dry_run)
            if a.command=="fonts" and not a.dry_run and not result["available"]:
                code=7
        elif a.command=="palettes":
            if a.action=="list":
                result=palette_names()
            elif a.action=="selected":
                result=resolve(a.app,config=a.config).palette
            else:
                result=palette(a.value)
                if getattr(a,"contrast",False):
                    result={"colors":result,"contrast":contrast_report(result)}
        elif a.command=="icons":
            r=IconRegistry()
            if a.action=="list":
                result=r.packs()
            elif a.action=="selected":
                result=resolve(a.app,config=a.config).icon_pack
            elif a.action in ("show","validate"):
                from .icons import ALIASES
                from .appearance import normalize_pack
                name=normalize_pack(a.value)
                roles=[role for role in ALIASES if r._find(name,role) is not None]
                result={"pack":name,"compatible":name in r.packs(),"roles":roles}
                if not result["compatible"]:
                    code=1
            else:
                from .icons import IconRenderer
                import base64
                data=IconRenderer(r,pack=resolve(a.app,config=a.config).icon_pack).get(a.value)
                result={"encoding":"base64","png":base64.b64encode(data).decode("ascii")}
        elif a.command=="fonts":
            if a.action=="list":
                result=discover_fonts() if (Paths.discover().gui/"fonts").is_symlink() else []
            elif a.action=="validate":
                result=font_report(a.value)
                if not result["available"]:
                    code=1
            else:
                result=dict(resolve(a.app,config=a.config).font_resource)
        else:
            cat=load_catalog(app_id=a.app,explicit=a.config)
            if a.action=="classify":
                result={"types":cat.types(a.value),"primary":cat.primary(a.value)}
            elif a.action=="match":
                result={"matches":cat.compile(a.type,a.extension).matches(a.value)}
            elif a.action=="show":
                result=dict(cat.entries)[a.value]
            else:
                result=dict(cat.entries)
    except (OSError,ValueError,RuntimeError,KeyError) as exc:
        print(str(exc),file=sys.stderr)
        code=error_code(exc)
        result={"schema_version":1,"ok":False,"error":str(exc),"exit_code":code}
    except KeyboardInterrupt:
        return 130
    print(json.dumps(result,indent=None if a.json else 2,ensure_ascii=False))
    return code

if __name__=="__main__":
    raise SystemExit(main())
