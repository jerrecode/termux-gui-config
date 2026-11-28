#!/usr/bin/env bash
# A deliberately disposable HOME; never changes the user's real ~/.termux.
set -Eeuo pipefail
original_home="$HOME"
exe="$(command -v termux-gui-config || true)"
if [[ -z "$exe" && -x "$original_home/.local/bin/termux-gui-config" ]]; then
    exe="$original_home/.local/bin/termux-gui-config"
fi
if [[ -z "$exe" ]]; then
    printf '%s\n' 'Install termux-gui-config first.' >&2
    exit 6
fi
temp_root="${TMPDIR:-/tmp}"
if [[ -z "${TMPDIR:-}" && -n "${PREFIX:-}" && -d "$PREFIX/tmp" ]]; then temp_root="$PREFIX/tmp"; fi
tmp="$(mktemp -d "$temp_root/tgc-device.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/home"
mkdir -m 700 "$HOME"
unset XDG_CONFIG_HOME XDG_DATA_HOME XDG_STATE_HOME XDG_CACHE_HOME
export TGC_ACCEPTANCE_EXE="$exe"
python - <<'PY'
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

home=Path.home()
exe=os.environ["TGC_ACCEPTANCE_EXE"]
termux=home/".termux"
gui=termux/"gui"
def invoke(*args,expected=0):
    p=subprocess.run([exe,*args],capture_output=True,text=True)
    if p.returncode!=expected:
        raise RuntimeError(f"{args}: {p.returncode} expected {expected}; {p.stdout} {p.stderr}")
    return json.loads(p.stdout)
def digest_tree():
    return {str(p.relative_to(home)):(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns)
            for p in home.rglob("*") if p.is_file() and not p.is_symlink()}
termux.mkdir()
( termux/"colors.properties").write_text("# acceptance sentinel\n")
( termux/"termux.properties").write_text("# acceptance sentinel\n")
first=invoke("check","--json",expected=1)
assert not (termux/"gui").exists(), "read-only check created GUI root"
normal=invoke("check","--repair","--json")
offline=invoke("check","--repair","--json","--offline")
assert normal["ok"] and offline["ok"]
assert (gui/"fonts").is_symlink() and os.readlink(gui/"fonts")=="../fonts"
assert (gui/"fonts").resolve()==(termux/"fonts").resolve()
assert len(list((gui/"palettes").glob("*.toml")))==9
before=digest_tree()
assert invoke("check","--repair","--json","--offline")["ok"]
assert invoke("check","--json")["ok"]
snapshot=invoke("config","resolve","--app","device-acceptance","--json")
assert snapshot["schema_version"]==1
assert invoke("filetypes","classify","clip.MP4","--json")["primary"]=="video"
assert digest_tree()==before, "idempotence or read-only behavior failed"
assert (termux/"colors.properties").read_text()=="# acceptance sentinel\n"
fragment=home/".config/termux-gui-config/env.sh"
exported=subprocess.check_output(["bash","-c",'. "$1"; printf "%s" "$TERMUX_GUI_HOME"',"bash",str(fragment)],text=True)
assert exported==str(gui)
doctor=invoke("doctor","--json")
actual_termux=doctor["capabilities"]["termux_detected"]
if not actual_termux:
    print("Portable run only; not an Android acceptance result.",file=sys.stderr)
print(json.dumps({"ok":True,"actual_termux":actual_termux,"platform":platform.platform(),
                  "python":sys.version,"version":invoke("version","--json"),
                  "font_resource":snapshot["font_resource"],"checks":["read-only fresh check","normal and offline repair",
                  "canonical font link","nine palettes","repeated idempotence","filename classification",
                  "terminal config preservation","shell environment","doctor"]},indent=2))
PY
