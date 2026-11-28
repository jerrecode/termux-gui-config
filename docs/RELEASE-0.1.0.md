# Termux GUI Config 0.1.0

First public GitHub release of the shared, application-independent Termux GUI configuration manager.

## Included

- Canonical shared resources under ~/.termux/gui/ and the shared font store.
- Nine semantic palettes, eleven verified Material icons, pinned Roboto fallback, font discovery, thirteen filename categories.
- Conservative initialization and repair, legacy migration, app-specific overrides and versioned read-only configuration snapshots.
- Managed install, update, rollback and uninstall, shell activation, integrity checks and recovery.
- Python, CLI/JSON, Go, Rust, JavaScript/TypeScript and C/C++ integration interfaces.
- Android-compatible atomic no-clobber publication when Python lacks os.link.

## Installation

From Termux, with Git and Python 3.11+ installed:

~~~bash
git clone --branch v0.1.0 https://github.com/jerrecode/termux-gui-config.git
cd termux-gui-config
bash install.sh --install-dependencies
. ./activate.sh
tgc check --repair --json --offline
~~~

Existing managed installations on main can run bash update.sh from their clean source checkout. A tagged checkout is pinned; use an explicit source checkout on main for subsequent fast-forward updates. The attached wheel is suitable for SDK installation with python -m pip install; the managed installer is supplied in the tagged repository. Verify the wheel and source distribution against SHA256SUMS.

## Validation and limitations

The implementation baseline 76192722ba70593aa34ad497e53879b182c4dce4 passed the complete physical Android 16/aarch64/Python 3.14.10 disposable lifecycle, core resource checks, and both named consumer snapshot resolutions. The production update and live doctor subsequently passed at 0aea703163b97b34ace4763962665de7a7a3b813. The release workflow reruns all tests before publishing the versioned assets.

Full consumer GUI rendering/filter behavior and operation with airplane mode enabled and Wi-Fi disabled are not established. Native arbitrary Android widget font-file selection is not established; system font remains the native fallback. Android 15 has not been physically tested in the recorded acceptance. The package does not depend on a GUI backend at runtime.

No project-wide source-code license has been selected; publication does not grant an open-source license. Bundled third-party assets retain their own license notices. No PyPI, npm or crates.io publication is performed.

Scope M0–M8 remains frozen. See ROADMAP.md and docs/DEVICE-VALIDATION.md.
