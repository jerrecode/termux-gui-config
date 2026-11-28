"""Managed shell integration: never modify unrelated text."""
import os
import shlex
import stat
import tempfile
import time
from .appearance import private_directory, publish_new, sync_directory

BEGIN="# BEGIN termux-gui-config managed environment"
END="# END termux-gui-config managed environment"
MARK="# Managed by termux-gui-config; generated environment"
BLOCK=BEGIN+'\nif [ -r "${XDG_CONFIG_HOME:-$HOME/.config}/termux-gui-config/env.sh" ]; then\n    . "${XDG_CONFIG_HOME:-$HOME/.config}/termux-gui-config/env.sh"\nfi\n'+END+"\n"
LIMIT=1024*1024

def shell_exports(paths):
    bin_dir=shlex.quote(str(paths.home/".local/bin"))
    return "\n".join("export "+k+"="+shlex.quote(v) for k,v in paths.exports().items())+"\n"+'case ":$PATH:" in *:'+bin_dir+':*) ;; *) export PATH='+bin_dir+':"$PATH" ;; esac\n'

def _read_owned(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        s=os.fstat(stream.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_size>LIMIT:
            raise ValueError("unsafe managed file: "+str(path))
        data=stream.read(LIMIT+1)
    if len(data)>LIMIT:
        raise ValueError("managed file too large")
    return data.decode("utf-8"),stat.S_IMODE(s.st_mode)

def _replace(path,old,new,mode,backup=False):
    if old==new:
        return False
    if backup:
        name=path.with_name(path.name+".tgc-backup-"+str(time.time_ns()))
        if not publish_new(name,old):
            raise ValueError("backup already exists")
    fd,tmp=tempfile.mkstemp(prefix=".tgc-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            os.fchmod(stream.fileno(),mode)
            stream.write(new)
            stream.flush()
            os.fsync(stream.fileno())
        if _read_owned(path)[0]!=old:
            raise ValueError("file changed during edit")
        os.replace(tmp,path)
        sync_directory(path.parent)
    finally:
        if os.path.lexists(tmp):
            os.unlink(tmp)
    return True

def environment(paths, *, mutate=False):
    directory=paths.config/"termux-gui-config"
    path=directory/"env.sh"
    expected=MARK+"\n"+shell_exports(paths)
    if paths.config.is_symlink() or directory.is_symlink():
        raise ValueError("unsafe environment directory symlink")
    if mutate:
        paths.config.mkdir(parents=True,exist_ok=True,mode=0o700)
        private_directory(paths.config)
        private_directory(directory)
        publish_new(path,expected)
    if not os.path.lexists(path):
        raise ValueError("missing environment fragment: "+str(path))
    old,mode=_read_owned(path)
    if old!=expected:
        if not mutate or not old.startswith(MARK+"\n"):
            raise ValueError("environment fragment differs; existing file preserved")
        _replace(path,old,expected,mode,backup=True)
    return str(path)

def bash_integration(paths, *, remove=False):
    path=paths.home/".bashrc"
    if not os.path.lexists(path):
        if remove:
            return False
        if publish_new(path,BLOCK):
            return True
    old,mode=_read_owned(path)
    if old.count(BEGIN)!=old.count(END) or old.count(BEGIN)>1:
        raise ValueError("malformed managed bash block; file preserved")
    if BEGIN in old:
        if BLOCK not in old:
            raise ValueError("modified managed bash block; file preserved")
        new=old.replace(BLOCK,"",1) if remove else old
    elif remove:
        return False
    else:
        new=old+("" if not old or old.endswith("\n") else "\n")+BLOCK
    return _replace(path,old,new,mode,backup=True)
