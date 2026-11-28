"""Staged wheel installation with owned launchers and rollback.

The managed CLI is isolated from application Python environments. Consumers may
install the same wheel in their own environment to import the SDK.
"""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from .appearance import private_directory, publish_new, sync_directory
from .environment import bash_integration
from .paths import Paths
from .errors import AcquisitionError, DependencyError, error_code

MARK="termux-gui-config managed installation v1\n"
NAMES=("termux-gui-config","tgc")
ENTRY="import sys; sys.path.insert(0,sys.argv.pop(1)); from termux_gui_config.cli import main; raise SystemExit(main())"

def _run(args,**kw):
    if shutil.which(str(args[0])) is None:
        raise DependencyError("required executable unavailable: "+str(args[0]))
    subprocess.run([str(x) for x in args],check=True,stdout=sys.stderr,**kw)

def _owned_dir(path):
    return not path.is_symlink() and path.is_dir() and path.stat().st_uid==os.getuid()

def _owned_marker(path):
    p=path/".owner"
    return _owned_dir(path) and not p.is_symlink() and p.is_file() and p.stat().st_size==len(MARK) and p.read_text()==MARK

def _store(paths):
    return paths.data/"termux-gui-config"

@contextmanager
def _locked(paths):
    base=_store(paths)
    paths.data.mkdir(parents=True,exist_ok=True,mode=0o700)
    private_directory(paths.data)
    if not os.path.lexists(base):
        private_directory(base)
    # A failed first publication (including older Android builds lacking
    # os.link) can leave only an empty private directory. Never adopt a
    # nonempty unmarked directory or a symlink.
    if not _owned_marker(base) and _owned_dir(base) and stat.S_IMODE(base.stat().st_mode)==0o700 and not any(base.iterdir()):
        publish_new(base/".owner",MARK)
    if not _owned_marker(base):
        raise ValueError("unowned installation directory: "+str(base))
    fd=os.open(base/".lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid():
            raise ValueError("unsafe installation lock")
        fcntl.flock(fd,fcntl.LOCK_EX)
        _recover_transaction(base)
        yield base
    finally:
        os.close(fd)

def _target(base,name):
    if not _owned_marker(base):
        raise ValueError("unowned installation directory")
    p=base/name
    if not os.path.lexists(p):
        return None
    if not p.is_symlink():
        raise ValueError("unexpected installation pointer: "+str(p))
    target=p.resolve(strict=True)
    if target.parent!=base.resolve() or not target.name.startswith("release-") or not _owned_marker(target):
        raise ValueError("unsafe installation pointer: "+str(p))
    return target

def _switch(base,name,target):
    p=base/name
    if os.path.lexists(p):
        _target(base,name)
    if target is None:
        if p.is_symlink():
            p.unlink()
            sync_directory(base)
        return
    tmp=base/(".link-"+uuid.uuid4().hex)
    try:
        tmp.symlink_to(target.name)
        os.replace(tmp,p)
        sync_directory(base)
    finally:
        if tmp.is_symlink():
            tmp.unlink()

def _release_name(base,name):
    if name is None:
        return None
    if not isinstance(name,str) or not name.startswith("release-") or len(name)!=40 or any(c not in "0123456789abcdef" for c in name[8:]):
        raise ValueError("invalid transaction release name")
    target=base/name
    if not _owned_marker(target):
        raise ValueError("transaction references unowned release")
    return target

def _read_transaction(base):
    path=base/".transaction.json"
    if not os.path.lexists(path):
        return None
    from .environment import _read_owned
    raw,_=_read_owned(path)
    if len(raw)>8192:
        raise ValueError("oversized installation transaction")
    data=json.loads(raw)
    if not isinstance(data,dict) or set(data)!={"schema_version","before","after"} or type(data["schema_version"]) is not int or data["schema_version"]!=1:
        raise ValueError("unsupported installation transaction")
    for state in ("before","after"):
        if not isinstance(data[state],dict) or set(data[state])!={"current","previous"}:
            raise ValueError("invalid transaction state")
        for name in data[state].values():
            _release_name(base,name)
    return data

def _recover_transaction(base):
    """Finish an authorized pointer switch. Never follow or delete unknown entries."""
    data=_read_transaction(base)
    if data is None:
        return False
    for pointer in ("current","previous"):
        current=_target(base,pointer)
        name=current.name if current else None
        if name not in (data["before"][pointer],data["after"][pointer]):
            raise ValueError("installation pointer changed outside transaction")
    for pointer in ("current","previous"):
        _switch(base,pointer,_release_name(base,data["after"][pointer]))
    (base/".transaction.json").unlink()
    sync_directory(base)
    return True

def _transition(base,current,previous):
    """Durably record desired state before either pointer is changed."""
    def name(p):
        return p.name if p else None
    data={"schema_version":1,
          "before":{p:name(_target(base,p)) for p in ("current","previous")},
          "after":{"current":name(current),"previous":name(previous)}}
    if not publish_new(base/".transaction.json",json.dumps(data)+"\n"):
        raise ValueError("unfinished installation transaction")
    _recover_transaction(base)

def _verify_record(release):
    """Verify installed package files against the wheel's local RECORD.
    This detects corruption, not an adversary able to rewrite RECORD itself.
    """
    import base64
    import csv
    import hashlib
    from itertools import islice
    site=release/"site"
    package=site/"termux_gui_config"
    if site.is_symlink() or package.is_symlink() or not package.is_dir():
        return {"ok":False,"checked":0,"error":"missing or unsafe package"}
    records=list(islice(site.glob("termux_gui_config-*.dist-info"),2))
    if len(records)!=1 or records[0].is_symlink():
        return {"ok":False,"checked":0,"error":"missing or ambiguous distribution metadata"}
    record=records[0]/"RECORD"
    checked=set()
    try:
        from .environment import _read_owned
        raw,_=_read_owned(record)
        for row in csv.reader(raw.splitlines()):
            if len(row)!=3:
                raise ValueError("invalid RECORD row")
            name,digest,size=row
            if not name.startswith("termux_gui_config/") or name.endswith(".pyc"):
                continue
            relative=Path(name)
            if relative.is_absolute() or ".." in relative.parts or name in checked:
                raise ValueError("unsafe or duplicate RECORD entry")
            path=site/relative
            if not path.resolve(strict=True).is_relative_to(package.resolve()) or path.is_symlink():
                raise ValueError("unsafe installed file")
            expected=int(size)
            if not 0<=expected<=32*1024*1024 or not digest.startswith("sha256="):
                raise ValueError("invalid installed file metadata")
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,"rb") as f:
                info=os.fstat(f.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size!=expected:
                    raise ValueError("size mismatch: "+name)
                h=hashlib.sha256()
                remaining=expected
                while remaining:
                    chunk=f.read(min(65536,remaining))
                    if not chunk:
                        raise ValueError("truncated installed file: "+name)
                    h.update(chunk)
                    remaining-=len(chunk)
                if f.read(1):
                    raise ValueError("installed file grew: "+name)
            actual="sha256="+base64.urlsafe_b64encode(h.digest()).rstrip(b"=").decode("ascii")
            if digest!=actual:
                raise ValueError("hash mismatch: "+name)
            checked.add(name)
        required={"termux_gui_config/__init__.py","termux_gui_config/cli.py","termux_gui_config/defaults/Roboto-Regular.ttf","termux_gui_config/defaults/material-icons.json"}
        if not required<=checked:
            raise ValueError("RECORD lacks required package files")
        return {"ok":True,"checked":len(checked)}
    except (OSError,ValueError,RuntimeError) as exc:
        return {"ok":False,"checked":len(checked),"error":str(exc)}

def installation_report(paths):
    """Read-only managed installation status, including pending recovery."""
    base=_store(paths)
    if not os.path.lexists(base):
        return {"status":"unmanaged","current":None,"previous":None}
    if not _owned_marker(base):
        raise ValueError("unowned installation directory")
    current=_target(base,"current")
    previous=_target(base,"previous")
    transaction=_read_transaction(base)
    _verify_launchers(paths,base)
    launchers={n:(_bin(paths)/n).is_file() and os.access(_bin(paths)/n,os.X_OK) for n in NAMES}
    def release_info(p):
        if p is None:
            return None
        site=p/"site"
        package=site/"termux_gui_config"
        healthy=(not site.is_symlink() and site.is_dir() and not package.is_symlink() and package.is_dir()
                 and all((package/n).is_file() and not (package/n).is_symlink() for n in ("__init__.py","cli.py")))
        return {"path":str(p),"entrypoints_present":healthy,"integrity":_verify_record(p)}
    active=release_info(current)
    prior=release_info(previous)
    # Report unreferenced owned releases without deleting possibly useful recovery data.
    from itertools import islice
    referenced={p for p in (current,previous) if p is not None}
    if transaction:
        referenced.update(_release_name(base,n) for state in ("before","after") for n in transaction[state].values() if n is not None)
    unreferenced=[str(p) for p in islice(base.glob("release-*"),1024) if p not in referenced and _owned_marker(p)]
    status="recovery_required" if transaction else "inactive" if current is None else "active" if active["entrypoints_present"] and active["integrity"]["ok"] and all(launchers.values()) else "damaged"
    return {"status":status,"current":active,"previous":prior,"launchers":launchers,"transaction_pending":transaction is not None,"unreferenced_owned_releases":sorted(unreferenced)}

def _launcher(base):
    shell=shutil.which("sh")
    if not shell or any(c.isspace() for c in shell):
        raise ValueError("cannot find a usable sh interpreter")
    return "#!"+shell+"\n# termux-gui-config owned launcher v1\nexec "+shlex.quote(sys.executable)+" -I -c "+shlex.quote(ENTRY)+" "+shlex.quote(str(base/"current/site"))+' "$@"\n'

def _bin(paths):
    return paths.home/".local/bin"

def _verify_launchers(paths,base):
    directory=_bin(paths)
    if directory.is_symlink() or directory.parent.is_symlink():
        raise ValueError("unsafe launcher directory")
    for name in NAMES:
        p=directory/name
        if os.path.lexists(p):
            if p.is_symlink() or not p.is_file() or p.stat().st_uid!=os.getuid() or p.stat().st_size>8192 or p.read_text()!=_launcher(base):
                raise ValueError("unowned or incompatible launcher: "+str(p))

def _install_launchers(paths,base,created):
    directory=_bin(paths)
    directory.parent.mkdir(exist_ok=True,mode=0o700)
    private_directory(directory.parent)
    private_directory(directory)
    _verify_launchers(paths,base)
    for name in NAMES:
        p=directory/name
        if publish_new(p,_launcher(base)):
            created.append(p)
        if not p.is_symlink() and p.read_text()==_launcher(base):
            p.chmod(0o700)
            sync_directory(directory)

def _smoke(release):
    site=release/"site"
    if not site.is_dir() or site.is_symlink():
        raise ValueError("release site missing or unsafe")
    _run([sys.executable,"-I","-c","import sys; sys.path.insert(0,sys.argv[1]); import termux_gui_config as p; from pathlib import Path; assert Path(p.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve()); print(p.__version__)",site])

def _bootstrap(release,offline):
    args=[sys.executable,"-I","-c",ENTRY,str(release/"site"),"check","--repair","--json"]
    if offline:
        args.append("--offline")
    proc=subprocess.run(args,stdout=subprocess.PIPE,text=True)
    result=json.loads(proc.stdout)
    if proc.returncode!=result.get("exit_code"):
        raise ValueError("bootstrap status mismatch")
    return result

def install(source,*,offline=False,no_shell=False,dry_run=False):
    paths=Paths.discover()
    source=Path(source).resolve(strict=True)
    if not (source/"pyproject.toml").is_file():
        raise ValueError("source checkout must contain pyproject.toml")
    if dry_run:
        return {"dry_run":True,"source":str(source),"destination":str(_store(paths))},0
    import importlib.util
    if importlib.util.find_spec("pip") is None:
        raise DependencyError("pip required for managed installation")
    if offline and any(importlib.util.find_spec(n) is None for n in ("setuptools","wheel")):
        raise DependencyError("offline installation requires setuptools and wheel")
    with _locked(paths) as base:
        _verify_launchers(paths,base)
        old=_target(base,"current")
        release=base/("release-"+uuid.uuid4().hex)
        private_directory(release)
        publish_new(release/".owner",MARK)
        switched=False
        created=[]
        shell_added=False
        try:
            with tempfile.TemporaryDirectory(prefix="wheel-",dir=base) as tmp:
                opts=["--no-index","--no-build-isolation"] if offline else []
                _run([sys.executable,"-m","pip","wheel","--no-deps","--wheel-dir",tmp,*opts,source])
                wheels=list(Path(tmp).glob("termux_gui_config-*.whl"))
                if len(wheels)!=1:
                    raise ValueError("expected exactly one project wheel")
                _run([sys.executable,"-m","pip","install","--no-deps","--no-index","--target",release/"site",wheels[0]])
            publish_new(release/"source.json",json.dumps({"source":str(source)})+"\n")
            _smoke(release)
            integrity=_verify_record(release)
            if not integrity["ok"]:
                raise AcquisitionError("staged wheel integrity: "+integrity["error"])
            report=_bootstrap(release,offline)
            if not report["ok"]:
                return {"installation":"not activated","resources":report},7
            _install_launchers(paths,base,created)
            if not no_shell:
                shell_added=bash_integration(paths)
            _transition(base,release,old)
            switched=True
            return {"installation":"active","release":str(release),"resources":report,
                    "activation":str(paths.config/"termux-gui-config/env.sh")},0
        finally:
            if not switched and not os.path.lexists(base/".transaction.json") and _target(base,"current")!=release:
                for p in created:
                    if not p.is_symlink() and p.is_file() and p.read_text()==_launcher(base):
                        p.unlink()
                if shell_added:
                    bash_integration(paths,remove=True)
                if _owned_marker(release):
                    shutil.rmtree(release)

def rollback(*,dry_run=False):
    paths=Paths.discover()
    if dry_run:
        return {"dry_run":True,"action":"rollback"},0
    with _locked(paths) as base:
        current=_target(base,"current")
        previous=_target(base,"previous")
        if previous is None:
            raise ValueError("no previous release")
        _smoke(previous)
        integrity=_verify_record(previous)
        if not integrity["ok"]:
            raise AcquisitionError("previous wheel integrity: "+integrity["error"])
        _transition(base,previous,current)
        return {"active":str(previous)},0

def update(source=None,*,offline=False,no_shell=False,dry_run=False):
    paths=Paths.discover()
    if source is None:
        if dry_run:
            current=_target(_store(paths),"current")
        else:
            with _locked(paths) as base:
                current=_target(base,"current")
        if current is None:
            raise ValueError("no active managed installation")
        metadata=current/"source.json"
        if metadata.is_symlink() or not metadata.is_file() or metadata.stat().st_size>8192:
            raise ValueError("unsafe release source metadata")
        source=json.loads(metadata.read_text())["source"]
    source=Path(source).resolve(strict=True)
    if not offline and not dry_run:
        if shutil.which("git") is None:
            raise DependencyError("git required for online update")
        status=subprocess.check_output(["git","-C",str(source),"status","--porcelain"],text=True)
        if status.strip():
            raise ValueError("source has local changes; commit or preserve them first")
        _run(["git","-C",source,"pull","--ff-only"])
    return install(source,offline=offline,no_shell=no_shell,dry_run=dry_run)

def uninstall(*,dry_run=False,remove_shell=True):
    paths=Paths.discover()
    base=_store(paths)
    if not os.path.lexists(base):
        return {"removed":[],"shared_resources":"preserved"},0
    if not _owned_marker(base):
        raise ValueError("unowned installation directory")
    if dry_run:
        _verify_launchers(paths,base)
        return {"dry_run":True,"software":str(base),"shared_resources":"preserved"},0
    with _locked(paths):
        _verify_launchers(paths,base)
        for name in ("current","previous"):
            _target(base,name)
        if remove_shell:
            bash_integration(paths,remove=True)
        removed=[]
        for name in NAMES:
            p=_bin(paths)/name
            if os.path.lexists(p):
                p.unlink()
                removed.append(str(p))
        _transition(base,None,None)
        for release in base.glob("release-*"):
            if _owned_marker(release):
                shutil.rmtree(release)
                removed.append(str(release))
        # Keep marker and lock directory to avoid concurrent lock inode replacement.
        return {"removed":removed,"shared_resources":"preserved"},0

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("install","update","rollback","uninstall"))
    p.add_argument("--source")
    p.add_argument("--offline",action="store_true")
    p.add_argument("--no-shell-integration",action="store_true")
    p.add_argument("--dry-run",action="store_true")
    p.add_argument("--json",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.action=="install":
            result,code=install(a.source or ".",offline=a.offline,no_shell=a.no_shell_integration,dry_run=a.dry_run)
        elif a.action=="update":
            result,code=update(a.source,offline=a.offline,no_shell=a.no_shell_integration,dry_run=a.dry_run)
        elif a.action=="rollback":
            result,code=rollback(dry_run=a.dry_run)
        else:
            result,code=uninstall(dry_run=a.dry_run,remove_shell=not a.no_shell_integration)
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as exc:
        print(str(exc),file=sys.stderr)
        code=error_code(exc,lifecycle=True)
        result={"schema_version":1,"ok":False,"error":str(exc),"exit_code":code}
    except KeyboardInterrupt:
        return 130
    print(json.dumps(result,indent=None if a.json else 2))
    return code

if __name__=="__main__":
    raise SystemExit(main())
