# Changelog

## 0.1.1

- Resolve application-specific fonts from config.toml, appearance.toml and fonts.toml, including explicit configuration and the legacy TFSW namespace; retain per-key inheritance and source provenance.
- Restrict automatically discovered dedicated font files to font selection so they cannot alter palettes or icon packs.
- Extend disposable installed-package lifecycle acceptance to cover named consumer font precedence, isolation and configuration preservation across install/update/rollback/uninstall.


- Document separately installed consumer SDKs, checksum-pinned offline wheels, isolated imports, exact version checks and migration for both named consumers.
- Verify built wheel and source distribution against package source, with isolated manager and consumer runtime acceptance in the existing CI matrix.

## 0.1.0 (2026-11-28)

- Extracted canonical palette, icon and filetype resources from historical TFSW.
- Added read-only Python SDK, versioned JSON, managed install/update/rollback/uninstall and shell integration.
- Bundled pinned Roboto and Material resources with SHA-256 integrity verification.
- Added backed-up explicit selection repair, current icon provenance auditing, missing-resource recovery and complete interrupted icon staging resumption.
- Added Go, Rust, JavaScript/TypeScript and C/C++ integration interfaces, and disposable physical-device acceptance scripts.

- Added Android-compatible atomic publication when Python lacks os.link, with non-destructive retry of an empty installation store.
- Verified actual Android 16/aarch64 managed installation, disposable acceptance harness and live doctor using Python 3.14.10.

- Fixed first-copy font provenance idempotence for local font bytes matching the bundled font.
- Verified all ten disposable lifecycle and preservation checks on Android 16/aarch64/Python 3.14.10; named consumer snapshot resolution also passed on-device.

First release authorized by the repository owner following successful Android installation and lifecycle acceptance. Consumer-specific GUI rendering and fully disconnected airplane-mode confirmation are not established. No project-wide source license has been selected.
