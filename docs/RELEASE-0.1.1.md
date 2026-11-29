# Termux GUI Config 0.1.1

Compatible maintenance release of configuration and snapshot schema v1. No new resource family, dependency, GUI backend or configuration layout.

## Correction

Application config.toml, appearance.toml and fonts.toml participate in per-key font resolution. The dedicated font file affects font selection only. Within a file, [fonts].default takes precedence over [appearance].font. Shared defaults, legacy TFSW namespace, canonical application sources, explicit configuration and caller overrides retain their documented precedence. Omitted keys inherit; source provenance is accurate. All resources stay centrally owned.

## Verification

The exact functional candidate 9d0a84208c3ca95e99c542a45b26d61bee9c1031 passed all twelve disposable lifecycle checks on Android 16/aarch64/Python 3.14.10. Both exact-candidate Linux CI runs passed. The release workflow requires a fresh complete Python 3.11/3.13/3.14 matrix, wheel and sdist source/metadata verification, independent installed manager and consumer isolation checks, device harnesses and Go/Rust/JavaScript/C integration. The release source runtime diff against the physical candidate is restricted to version metadata.

## Distribution and migration

Install the managed CLI from the immutable source for this release, not a moving development branch. The wheel is for the consumer's actual Python interpreter (including isolated -I -B execution); managed CLI installation and resource initialization are separate. Use the release asset SHA256SUMS and record the independently reviewed digest and revision in each consumer's lock/pin. No mandatory global pip installation.

```bash
# In a disposable directory containing the reviewed release assets:
sha256sum --check --strict SHA256SUMS
# Set CONSUMER_PYTHON to the exact application interpreter.
"$CONSUMER_PYTHON" -m pip install --no-deps --no-index termux_gui_config-0.1.1-py3-none-any.whl
"$CONSUMER_PYTHON" -I -B -c 'import termux_gui_config as c; assert c.__version__ == "0.1.1"; print(c.__version__, c.__file__)'
```

Pin termux-gui-config==0.1.1; review the release source commit and wheel SHA-256 before changing both consumers' dependency metadata. See [integration](APPLICATION-INTEGRATION.md) and [consumer migration](TERMUX-FSWIDGETS-INTEGRATION.md). Only remove the v0.1.0 font workaround after equivalent consumer regression tests pass. Manager and SDK may live in separate Python environments. No app uninstall may remove shared assets.

## Limitations

Native arbitrary Android widget font-file rendering is not established; native effective font remains system. Custom renderers can use the resolved resource path. Android 15, fully disconnected airplane mode with Wi-Fi disabled and complete visual/filter acceptance across consumers remain separate evidence requirements unless subsequently recorded in device validation. Available VidSem component rendering/touch and TFSW geometry evidence is not full GUI acceptance. No stable FSWidgets release is required for this independent SDK correction. No source-wide license has been selected; no additional rights are granted by publishing a patch. Existing bundled Material and Roboto licenses and provenance remain intact. No change to v0.1.0 artifacts or tag.
