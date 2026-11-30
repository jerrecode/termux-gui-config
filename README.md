# Termux GUI Config

Independent owner of the shared Termux GUI namespace. Python 3.11+; no mandatory GUI binding or third-party runtime library. Source version 0.1.1; see [GitHub Releases](https://github.com/jerrecode/termux-gui-config/releases) for published versions. First release: managed installation, core acceptance and full disposable software lifecycle verified on Android 16/aarch64 with Python 3.14.10. See the release notes for remaining validation limitations.

## Install and activate

In Termux:

~~~bash
pkg install git python
git clone https://github.com/jerrecode/termux-gui-config.git
cd termux-gui-config
bash install.sh
. ./activate.sh
termux-gui-config check --repair --json --offline
~~~

The managed installer stages a wheel in XDG_DATA_HOME (default ~/.local/share), smoke-tests it, initializes shared resources, and publishes launchers in ~/.local/bin. It adds a managed Bash source block unless --no-shell-integration is passed. Activation exports the canonical paths and adds ~/.local/bin to PATH. A child installer cannot modify its parent's environment.

Offline source installation requires pip, setuptools and wheel already installed; use bash install.sh --offline. Build isolation otherwise obtains build dependencies. The managed CLI's private software tree does not install an importable SDK into another interpreter. Install the verified wheel in the actual consumer environment separately; Python -I ignores PYTHONPATH and user-site packages. See [the isolated runtime installation and diagnostic contract](docs/APPLICATION-INTEGRATION.md).

~~~bash
python -m pip install build
bash build.sh
python -m pip install dist/*.whl
bash update.sh
termux-gui-config rollback
bash uninstall.sh
~~~

Update fast-forwards the source checkout only when clean; offline update uses the local source. Rollback switches to the previous managed software release. Uninstall removes owned launchers, releases and the exact managed shell block, not the shared GUI resources. pip-installed copies must be removed using pip.

Use `bash install.sh --install-dependencies` to authorize installing missing Python/pip packages on Termux. Use `termux-gui-config doctor --json` for capability and resource diagnostics.

## Shared namespace

~~~text
~/.termux/gui/
  appearance.toml
  fonts.toml
  filetypes.toml
  palettes/*.toml
  icons/<pack>/*.png
  fonts -> ../fonts
~/.termux/fonts/
$XDG_CONFIG_HOME/termux-gui-config/env.sh
$XDG_CONFIG_HOME/<application-id>/{config,appearance,fonts,filetypes}.toml
~~~

The ordinary Termux terminal configuration is independent. A local terminal font may seed a copy but is never modified. App overrides inherit omitted shared settings. The TFSW legacy directory ~/.config/tfsw and old material-tfsw pack name remain supported.

## Commands

~~~bash
termux-gui-config check
termux-gui-config check --repair --json
termux-gui-config check --repair --json --offline
termux-gui-config config resolve --app termux-fswidgets --json
termux-gui-config config get appearance.palette
termux-gui-config palettes list
termux-gui-config palettes validate oled-blue --contrast
termux-gui-config palettes select oled-cyan
termux-gui-config icons list
termux-gui-config icons resolve directory --json
termux-gui-config fonts list
termux-gui-config fonts select system
termux-gui-config filetypes classify example.tar.gz
termux-gui-config filetypes match clip.mp4 --type media
termux-gui-config env --shell bash
~~~

Check is read-only. Repair fills missing infrastructure and reports conflicts rather than overwriting existing user resources. Explicit select commands validate the selected resource and back up modified configuration. Add --dry-run to mutating resource commands to avoid writes. Invalid explicit selections are preserved by default; use the relevant select command or check --repair --fix-selections to correct them with backups. See [initialization and recovery](docs/INITIALIZATION.md).

JSON check reports have schema version 1, an ok flag, stages and exit_code. Exit codes: 0 success, 1 check inconsistency, 2 invalid input/config, 3 unsupported operation/capability, 4 acquisition or verification failure, 5 filesystem/installation failure, 6 missing dependency, 7 partial repair, 130 interrupt. A repair with multiple independent resource failures returns 7 and reports per-stage diagnostics.

## Python SDK

~~~python
from termux_gui_config import resolve, initialize
from termux_gui_config.resources import palettes, icons, fonts, filetypes

settings = resolve(app_id="termux-fswidgets")
print(settings.palette, settings.icon_pack, settings.font)
print(settings.requested, settings.provenance)
colors = palettes.load("oled-blue")
png = icons.resolve("directory")
font_path = fonts.resolve()
catalogue = filetypes.load(app_id="termux-vidsem")
visibility = catalogue.compile(types=("image", "video"))
selection = catalogue.compile(suffixes=("json",))
~~~

Font paths can be used by renderers that actually support loading custom fonts; arbitrary native Android widget font selection is not established. The reserved system palette falls back to graphite, not Android dynamic colors. Filename classifications are based on extensions, not verified MIME/content type.

## Resources, offline behavior and security

The nine historical palettes and eleven Material PNG mappings are bundled. A pinned static Roboto Regular fallback is included with SHA-256 and upstream license; local sources take priority. Normal bootstrap deliberately prefers bundled verified icon assets to networking. Explicit icon default installation can attempt pinned downloads. Existing custom packs and palettes are preserved. See [source provenance](docs/SOURCE-PROVENANCE.md) and [security limitations](docs/SECURITY.md).

## Development and integration

~~~bash
bash scripts/test.sh
bash build.sh
~~~

CI builds and installs wheels before running regression tests. See [configuration](docs/CONFIGURATION.md), [generic integration](docs/APPLICATION-INTEGRATION.md), [TFSW integration](docs/TERMUX-FSWIDGETS-INTEGRATION.md), [Android acceptance](docs/DEVICE-VALIDATION.md) and [milestones](ROADMAP.md). The first release preserves the frozen feature scope. Core Android acceptance and the complete disposable managed lifecycle (including resource preservation) have passed. Remaining disconnected-operation and consumer-rendering evidence gaps are documented in the acceptance record. Lifecycle transaction recovery, installed-file integrity checking and Go/Rust/JS/C bindings are implemented. See [bindings](bindings/README.md). A disposable-device smoke test is described in [Android acceptance](docs/DEVICE-VALIDATION.md). Project-wide source license awaits owner selection; the included Material and Roboto assets have their separate Apache-2.0 licenses.

## Development verification

The frozen [roadmap](ROADMAP.md) governs completion. [Language bindings](bindings/README.md) and [initialization/recovery](docs/INITIALIZATION.md) document the existing implementation. Run `python scripts/benchmark.py` after installing the SDK to measure performance on the actual target environment. The benchmark uses disposable homes and reports wall-clock latency and process peak RSS.

## Agent handoff

See [AGENTS.md](AGENTS.md) and [TODO.md](TODO.md) for the current repository responsibilities, verified maintenance baseline, existing evidence gaps and safe continuation procedure. The frozen roadmap is unchanged.
