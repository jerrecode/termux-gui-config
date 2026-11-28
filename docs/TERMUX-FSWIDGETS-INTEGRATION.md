# Consumer integration

The current TFSW main branch delegates bootstrap to `termux-gui-config check --repair --json` (append `--offline` for offline installations) and uses its exit status. Do not copy bootstrap code back into TFSW.

For runtime Python integration, install the SDK wheel in the application's Python environment and call:

```python
from termux_gui_config import resolve
settings = resolve(app_id="termux-fswidgets")
colors = settings.colors
catalogue = settings.filetypes
visibility = catalogue.compile(types=("image", "video"))
selection = catalogue.compile(suffixes=("png",))
```

The same interface works for termux-vidsem and arbitrary validated application identifiers. Resource rendering is consumer-owned. Native text widgets must not claim arbitrary font support from a resolved font file alone. Keep TFSW's existing read-only fallbacks until device acceptance and API stabilization.

## Follow-up compatibility

The released v0.1.0 SDK omits application fonts.toml and [fonts].default in explicit appearance resolution. TFSW's pinned adapter compensates and preserves provenance. The development correction reads these sources directly for every application, retaining the consumer precedence. Do not remove the adapter or change the consumer's exact release pin before a separately verified compatible SDK release. VidSem has not yet declared or exercised its runtime SDK dependency.
