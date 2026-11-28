"""CLI and versioned JSON interface."""
import argparse
import json
import shlex
import sys
from . import __version__, resolve, check
from .paths import Paths
from .appearance import palette, palette_names, shared_defaults
from .icons import IconRegistry
from .fonts import font_report
from .filetypes import load_catalog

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
    for name in ("paths","version"):
        common(subs.add_parser(name))
    q=common(subs.add_parser("env"))
    q.add_argument("--shell",choices=["bash"])
    for group, commands in {"config":("show","validate","get","resolve"),
                            "palettes":("list","show","validate","selected"),
                            "icons":("list","selected","resolve"),
                            "fonts":("selected","resolve"),
                            "filetypes":("list","show","classify","match","validate")}.items():
        q=subs.add_parser(group)
        sub=q.add_subparsers(dest="action",required=True)
        for cmd in commands:
            a=common(sub.add_parser(cmd))
            if cmd in ("show","validate") and group=="palettes" or cmd=="show" and group=="filetypes" or cmd=="get" or cmd in ("classify","match") or group=="icons" and cmd=="resolve":
                a.add_argument("value")
            if group=="filetypes" and cmd=="match":
                a.add_argument("--type",action="append",default=[])
                a.add_argument("--extension",action="append",default=[])
    a=p.parse_args(argv)
    code=0
    try:
        if a.command in ("check","init","repair","doctor","status"):
            result=check(repair=a.command in ("init","repair") or getattr(a,"repair",False),
                         offline=a.offline,dry_run=a.dry_run)
            code=result["exit_code"]
        elif a.command=="version":
            result={"version":__version__}
        elif a.command in ("paths","env"):
            result=Paths.discover().exports()
            if getattr(a,"shell",None):
                print("\n".join("export "+k+"="+shlex.quote(v) for k,v in result.items()))
                return 0
        elif a.command=="config":
            result=resolve(a.app,config=a.config).as_dict()
            if a.action=="get":
                for key in a.value.split("."):
                    result=result[key]
            elif a.action=="validate" and result["diagnostics"]:
                code=1
        elif a.command=="palettes":
            if a.action=="list":
                result=palette_names()
            elif a.action=="selected":
                result=resolve(a.app,config=a.config).palette
            else:
                result=palette(a.value)
        elif a.command=="icons":
            r=IconRegistry()
            if a.action=="list":
                result=r.packs()
            elif a.action=="selected":
                result=resolve(a.app,config=a.config).icon_pack
            else:
                from .icons import IconRenderer
                import base64
                data=IconRenderer(r,pack=resolve(a.app,config=a.config).icon_pack).get(a.value)
                result={"encoding":"base64","png":base64.b64encode(data).decode("ascii")}
        elif a.command=="fonts":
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
        result={"schema_version":1,"ok":False,"error":str(exc)}
        code=2
    except KeyboardInterrupt:
        return 130
    print(json.dumps(result,indent=None if a.json else 2,ensure_ascii=False))
    return code

if __name__=="__main__":
    raise SystemExit(main())
