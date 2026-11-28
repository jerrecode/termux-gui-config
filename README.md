# Termux GUI Config

Independent owner of `~/.termux/gui/` for Termux GUI applications. Python 3.11+; no GUI binding required. Initial development version, not a validated release.

## Installation (development)

Clone the repository, then from its root:

```sh
python -m pip install --user .
termux-gui-config check --repair --json --offline
```

Use a virtual environment if user installation is unavailable. Linux and Termux package prerequisites differ. The initial package has no runtime third-party dependencies.

## Interface

```sh
termux-gui-config check
termux-gui-config check --repair --json
termux-gui-config check --repair --json --offline
termux-gui-config config resolve --app termux-fswidgets --json
termux-gui-config palettes list
termux-gui-config filetypes classify example.tar.gz
termux-gui-config env --shell bash
```

Check is read-only; repair creates missing resources, does not overwrite existing palettes or terminal files and reports conflicts. The default Material assets are bundled and verified, so bootstrap does not need network access. Font initialization uses local fonts only at this checkpoint; missing fonts yield a partial result. Native Android text rendering support is not inferred from a font file.

```python
from termux_gui_config import resolve, initialize
snapshot = resolve(app_id="termux-fswidgets")
print(snapshot.palette, snapshot.icon_pack, snapshot.font)
print(snapshot.filetypes.types("clip.mp4"))
```

The SDK reads packaged defaults, legacy shared icon selection, shared configuration and application-specific configuration in that order; explicit overrides win. The filetype resolver is application-independent and supports independent compiled filters.

JSON check reports have schema version 1, an ok flag, stages and exit_code. Current codes: 0 success, 1 check inconsistency, 2 invalid input/config, 7 partial repair, 130 interrupt.

## Status

Initial implementation only. See [ROADMAP.md](ROADMAP.md) and [source provenance](docs/SOURCE-PROVENANCE.md). No actual Android acceptance or installed-wheel test has yet been recorded. Lifecycle scripts, full resource management commands, font fallback acquisition, and broader validation remain in progress. Project-wide license pending owner selection; Material assets retain Apache-2.0.
