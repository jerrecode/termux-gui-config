#!/usr/bin/env bash
# Tests the existing acceptance criteria without touching the installed manager.
set -Eeuo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
temp_root="${TMPDIR:-/tmp}"
if [[ -z "${TMPDIR:-}" && -n "${PREFIX:-}" && -d "$PREFIX/tmp" ]]; then temp_root="$PREFIX/tmp"; fi
tmp="$(mktemp -d "$temp_root/tgc-lifecycle.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/home"
mkdir -m 700 "$HOME" "$tmp/source"
unset XDG_CONFIG_HOME XDG_DATA_HOME XDG_STATE_HOME XDG_CACHE_HOME PYTHONPATH BASH_ENV ENV
# Prevent inherited shared path variables from pointing at the real HOME.
for name in ${!TERMUX_GUI_@}; do unset "$name"; done
export PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_INDEX=1
cp -R "$root/src" "$root/scripts" "$tmp/source/"
cp "$root/pyproject.toml" "$root/README.md" "$root/install.sh" "$root/update.sh" "$root/uninstall.sh" "$tmp/source/"
export TGC_TEST_SOURCE="$tmp/source"
export TGC_TEST_REVISION="$(git -C "$root" rev-parse HEAD 2>/dev/null || printf unknown)"
python - <<'PY'
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

home=Path.home()
source=Path(os.environ["TGC_TEST_SOURCE"])
termux=home/".termux"
gui=termux/"gui"
termux.mkdir()
# Use the existing bundled font as a valid terminal-font sentinel.
shutil.copyfile(source/"src/termux_gui_config/defaults/Roboto-Regular.ttf",termux/"font.ttf")
(home/".bashrc").write_text("# preserve existing shell content\n")
(termux/"colors.properties").write_text("# preserve colors\n")
(termux/"termux.properties").write_text("# preserve properties\n")
def invoke(*args):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True)
    if p.returncode:
        raise RuntimeError(f"{args}: exit {p.returncode}\n{p.stdout}\n{p.stderr}")
    return json.loads(p.stdout)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def resources():
    return {str(p.relative_to(termux)):digest(p) for p in termux.rglob("*")
            if p.is_file() and not p.is_symlink() and p.name!=".bootstrap.lock"}
def require(value, message):
    if not value:
        raise RuntimeError(message)
def require_resources(before,action):
    after=resources()
    delta={"added":sorted(after.keys()-before.keys()),
           "removed":sorted(before.keys()-after.keys()),
           "changed":sorted(k for k in before.keys()&after.keys() if before[k]!=after[k])}
    require(after==before,action+" modified resources: "+json.dumps(delta))
terminal={name:digest(termux/name) for name in ("font.ttf","colors.properties","termux.properties")}
print("Testing isolated managed installation...",file=sys.stderr,flush=True)
first=invoke("bash",source/"install.sh","--offline")
exe=home/".local/bin/termux-gui-config"
require(first["installation"]=="active","install did not activate")
require(invoke(exe,"doctor","--json")["ok"],"initial doctor failed")
# Create user-modified valid resources and select them explicitly.
custom_palette=gui/"palettes/acceptance-custom.toml"
custom_palette.write_text((gui/"palettes/oled-blue.toml").read_text().replace("#398BFF","#4288EE"))
custom_pack=gui/"icons/acceptance-custom"
shutil.copytree(gui/"icons/material-design",custom_pack)
(custom_pack/"SOURCE.json").unlink()
shutil.copyfile(custom_pack/"video.png",custom_pack/"file.png")
invoke(exe,"palettes","select","acceptance-custom","--json")
invoke(exe,"icons","select","acceptance-custom","--json")
before=resources()
require(invoke(exe,"check","--repair","--json","--offline")["ok"],"offline repair failed")
snapshot=invoke(exe,"config","resolve","--app","termux-fswidgets","--json")
require(snapshot["palette"]=="acceptance-custom" and snapshot["icon_pack"]=="acceptance-custom","custom selection changed")
require(snapshot["colors"]["accent_primary"]=="#4288EE","custom color not resolved")
require(not snapshot["diagnostics"],"unexpected resolver diagnostics")
require_resources(before,"repair")
# Start a new Bash process without inheriting any of the generated exports.
out=subprocess.check_output(["bash","--noprofile","--rcfile",str(home/".bashrc"),"-ic",
    'printf "%s\\n" "$TERMUX_GUI_HOME"; command -v termux-gui-config'],text=True,stderr=subprocess.PIPE)
require(out.splitlines()==[str(gui),str(exe)],"fresh Bash startup failed: "+out)
print("Testing isolated update and rollback...",file=sys.stderr,flush=True)
second=invoke("bash",source/"update.sh","--offline")
require(second["release"]!=first["release"],"update did not stage new release")
require(invoke(exe,"doctor","--json")["installation"]["current"]["integrity"]["ok"],"updated release integrity failed")
require(invoke(exe,"rollback","--json")["active"]==first["release"],"rollback did not restore first release")
require(invoke(exe,"doctor","--json")["ok"],"rollback doctor failed")
require_resources(before,"update or rollback")
print("Testing isolated uninstall...",file=sys.stderr,flush=True)
invoke(exe,"uninstall","--json")
require(not exe.exists() and not (home/".local/bin/tgc").exists(),"launchers survived uninstall")
require_resources(before,"uninstall")
require((gui/"fonts").is_symlink() and os.readlink(gui/"fonts")=="../fonts","font alias was modified")
require(all(digest(termux/name)==value for name,value in terminal.items()),"terminal files changed")
require((home/".bashrc").read_text()=="# preserve existing shell content\n","uninstall modified unrelated Bash configuration")
print(json.dumps({"ok":True,"actual_termux":platform.system()=="Android" or bool(os.environ.get("TERMUX_VERSION")),
    "platform":platform.platform(),"python":platform.python_version(),"revision":os.environ["TGC_TEST_REVISION"],
    "checks":["offline managed install","custom palette preservation","custom icon pack preservation",
    "terminal font and settings preservation","fresh Bash startup","offline update","rollback",
    "release integrity","uninstall","shared resource preservation"]},indent=2))
PY
