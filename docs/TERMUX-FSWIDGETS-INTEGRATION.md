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

The released v0.1.0 SDK omits application fonts.toml and [fonts].default in explicit appearance resolution. TFSW's pinned adapter compensates and preserves provenance. The development correction reads these sources directly for every application, retaining the consumer precedence. Do not remove the adapter or change the consumer's exact release pin before a separately verified compatible SDK release. VidSem now declares the SDK in its GUI extra and has exercised the reviewed v0.1.0 wheel in its isolated native runtime. Its separate local_font adapter compensates for the same omission.

## Coordinated migration (only after a verified stable patch is published)

Both consumers must review the release metadata, immutable revision and wheel
SHA-256; stage the same exact stable SDK version in their respective Python
environments and verify isolated imports before activation. Do not change a
consumer pin to a development commit.

- FSWidgets: update SDK_VERSION, SDK_REVISION, package dependency and
  installer pin/checks together. Delegate font resolution to SDK resolve
  instead of injecting font_override into caller overrides or replacing
  provenance. Keep the optional missing-explicit-config compatibility,
  legacy browser icon behavior, caller overrides, source fallback and
  delegated bootstrap until their own tests prove they are unnecessary.
  Compare the standalone and embedded host snapshots and rerun installed
  filtering, font and shared resource tests. Copy-publication is independent.
- VidSem: update CONFIG_VERSION, CONFIG_REVISION, CONFIG_WHEEL and
  CONFIG_WHEEL_SHA256 together with the GUI extra and documented commands.
  Replace local_font and the provenance rewrite with
  sdk.resolve(app_id="termux-vidsem", home=home). Remove only imports now
  proven unused. Keep exact version enforcement, independent manager/SDK
  diagnostics and the FSWidgets stable GUI gate. Test -I -B in the actual
  runtime and shared semantic tokens in preview and annotation controls.

Both: verify sparse same-name overrides, legacy TFSW precedence, explicit and
caller overrides, XDG and explicit HOME behavior, central resource paths,
font native fallback fields, independent visibility/selection filters and
no configuration writes on resolve. The SDK remains independent of both
consumers; their stable releases are not prerequisites to SDK maintenance.
