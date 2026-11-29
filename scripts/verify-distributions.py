#!/usr/bin/env python3
"""Verify real distributions and independent installed consumer environments."""
from email.parser import BytesParser
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import venv
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
NAME = "termux_gui_config"

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def run(*args, env=None, expected=0):
    p = subprocess.run([str(a) for a in args], env=env, capture_output=True, text=True)
    if p.returncode != expected:
        raise RuntimeError(f"{args}: exit {p.returncode}, expected {expected}\n{p.stdout}\n{p.stderr}")
    return p.stdout

def metadata(raw):
    m = BytesParser().parsebytes(raw)
    require(m["Name"] == "termux-gui-config" and m["Version"] == VERSION,
            "incorrect distribution metadata")
    require(m["Requires-Python"] == ">=3.11" and not m.get_all("Requires-Dist"),
            "unexpected Python or runtime dependency contract")

def verify_archives(wheel, sdist):
    source = ROOT / "src" / NAME
    files = {NAME + "/" + p.relative_to(source).as_posix(): p.read_bytes()
             for p in source.rglob("*")
             if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    with zipfile.ZipFile(wheel) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "duplicate wheel paths")
        for path, content in files.items():
            require(z.read(path) == content, f"wheel source mismatch: {path}")
        prefix = f"{NAME}-{VERSION}.dist-info/"
        metadata(z.read(prefix + "METADATA"))
        require(b"Tag: py3-none-any" in z.read(prefix + "WHEEL"), "unexpected wheel tag")
        ep = z.read(prefix + "entry_points.txt").decode()
        for name in ("tgc", "termux-gui-config"):
            require(f"{name} = termux_gui_config.cli:main" in ep, f"missing entry point {name}")
    with tarfile.open(sdist, "r:gz") as t:
        names = t.getnames()
        require(len(names) == len(set(names)), "duplicate sdist paths")
        prefix = f"{NAME}-{VERSION}/"
        for path, content in files.items():
            require(t.extractfile(prefix + "src/" + path).read() == content, f"sdist source mismatch: {path}")
        metadata(t.extractfile(prefix + "PKG-INFO").read())
        require(t.extractfile(prefix + "pyproject.toml").read() == (ROOT / "pyproject.toml").read_bytes(),
                "sdist build metadata differs")
    return len(files)

def tree(root):
    return {str(p.relative_to(root)): ("link", os.readlink(p)) if p.is_symlink()
            else ("file", hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            if p.is_file() else ("dir",)
            for p in root.rglob("*")}

def create_env(path):
    # No ensurepip/network required in the target environment. Use the
    # existing supported pip's --python option to install a local wheel.
    venv.EnvBuilder(with_pip=False).create(path)
    return path / "bin/python"

def install(python, wheel, env):
    run(sys.executable, "-m", "pip", "--python", python, "install",
        "--no-index", "--no-deps", wheel, env=env)

def verify_runtime(wheel):
    with tempfile.TemporaryDirectory(prefix="tgc-consumer-") as tmp:
        root = Path(tmp)
        home = root / "home"
        home.mkdir()
        xdg = root / "app-config"
        env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(xdg),
               "PIP_NO_INDEX": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1",
               "PIP_CONFIG_FILE": os.devnull}
        for key in ("XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "PYTHONHOME", "PYTHONPATH",
                    "PIP_TARGET", "PIP_PREFIX", "PIP_USER"):
            env.pop(key, None)
        for key in tuple(env):
            if key.startswith("TERMUX_GUI_"):
                env.pop(key)
        manager = create_env(root / "manager")
        consumer = create_env(root / "consumer")
        install(manager, wheel, env)
        cli = manager.parent / "termux-gui-config"
        require(run(cli, "--version", env=env).strip() == VERSION, "manager version mismatch")
        report = json.loads(run(cli, "check", "--repair", "--json", "--offline", env=env))
        require(report["ok"], "independent manager repair failed")
        isolated = {**env, "PYTHONPATH": str(ROOT / "src")}
        missing = run(consumer, "-I", "-B", "-c",
                      "import importlib.util; print(importlib.util.find_spec('termux_gui_config'))", env=isolated)
        require(missing.strip() == "None", "manager leaked SDK into isolated consumer")
        # A deliberately poisoned PYTHONPATH remains ignored by -I.
        install(consumer, wheel, env)
        for app, name, content in (
            ("tfsw", "fonts.toml", '[fonts]\ndefault="system"\n'),
            ("termux-fswidgets", "appearance.toml", '[appearance]\npalette="oled-cyan"\n'),
            ("termux-vidsem", "fonts.toml", '[appearance]\npalette="graphite"\n[fonts]\ndefault="fonts/font.ttf"\n'),
            ("termux-vidsem", "filetypes.toml", '[filetypes]\nvideo=["mkv"]\n'),
        ):
            p = xdg / app / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
        before = (tree(home), tree(xdg))
        code = r'''
import importlib.metadata as md
import json
from pathlib import Path
import re
import sys
import termux_gui_config as sdk

version, xdg, home = sys.argv[1:]
assert sdk.__version__ == md.version("termux-gui-config") == version
assert Path(sdk.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
shared = sdk.resolve()
fs = sdk.resolve("termux-fswidgets")
vid = sdk.resolve("termux-vidsem")
assert fs.palette == "oled-cyan" and fs.font == "system"
assert fs.provenance["font"] == str(Path(xdg) / "tfsw/fonts.toml")
assert vid.palette == shared.palette and vid.icon_pack == shared.icon_pack
assert vid.font == "fonts/font.ttf" and vid.font_resource["available"]
assert vid.provenance["font"] == str(Path(xdg) / "termux-vidsem/fonts.toml")
assert vid.font_resource["native_effective"] == "system"
assert vid.font_resource["native_custom_font_supported"] is False
assert Path(vid.font_resource["resolved_path"]).resolve().is_relative_to(Path(home) / ".termux/fonts")
assert sdk.resolve("termux-vidsem", home=home).provenance["font"] == shared.provenance["font"]
assert sdk.resolve("termux-vidsem", overrides={"font":"system"}).provenance["font"] == "caller"
assert sdk.resolve("termux-fswidgets", config=Path(xdg)/"termux-vidsem/fonts.toml").font == "fonts/font.ttf"
tokens = {"background","surface","accent_primary","text_on_accent","text_primary","text_secondary"}
for s in (shared, fs, vid):
    assert s.as_dict()["schema_version"] == 1 and not s.diagnostics
    assert tokens <= s.colors.keys()
    assert all(re.fullmatch(r"#[0-9a-fA-F]{6}", s.colors[k]) for k in tokens)
assert vid.filetypes.primary("clip.MKV") == "video"
assert not vid.filetypes.compile(types=("video",)).matches("clip.mp4")
assert shared.filetypes.compile(types=("video",)).matches("clip.mp4")
assert vid.filetypes.compile(types=("image","video")).matches("photo.png")
assert not vid.filetypes.compile(types=("video",)).matches("photo.png")
print(json.dumps({"sdk": sdk.__version__, "module": sdk.__file__, "snapshot": vid.as_dict()}))
'''
        result = json.loads(run(consumer, "-I", "-B", "-c", code, VERSION, xdg, home, env=isolated))
        manager_snapshot = json.loads(run(cli, "config", "resolve", "--app", "termux-vidsem", "--json", env=env))
        require(result["snapshot"] == manager_snapshot, "CLI/SDK snapshot contract differs")
        require((tree(home), tree(xdg)) == before, "read-only resolution modified resources")
        return result["sdk"]

def main():
    dist = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist").resolve()
    wheel = dist / f"{NAME}-{VERSION}-py3-none-any.whl"
    sdist = dist / f"{NAME}-{VERSION}.tar.gz"
    count = verify_archives(wheel, sdist)
    version = verify_runtime(wheel)
    print(json.dumps({"ok": True, "version": version, "package_files_verified": count,
                      "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
                      "sdist_sha256": hashlib.sha256(sdist.read_bytes()).hexdigest(),
                      "isolated_manager_and_consumer": "passed",
                      "native_gui_rendering": "not tested"}, indent=2))

if __name__ == "__main__":
    main()
