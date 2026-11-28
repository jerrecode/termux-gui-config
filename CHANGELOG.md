# Changelog

## Unreleased (0.1.0.dev0)

- Extracted canonical palette, icon and filetype resources from historical TFSW.
- Added read-only Python SDK, versioned JSON, managed install/update/rollback/uninstall and shell integration.
- Bundled pinned Roboto and Material resources with SHA-256 integrity verification.
- Added backed-up explicit selection repair, current icon provenance auditing, missing-resource recovery and complete interrupted icon staging resumption.
- Added initial standard-library Go snapshot reader, and a disposable physical-device acceptance script.

- Added Android-compatible atomic publication when Python lacks os.link, with non-destructive retry of an empty installation store.
- Verified actual Android 16/aarch64 managed installation, disposable acceptance harness and live doctor using Python 3.14.10.

- Fixed first-copy font provenance idempotence for local font bytes matching the bundled font.
- Verified all ten disposable lifecycle and preservation checks on Android 16/aarch64/Python 3.14.10; named consumer snapshot resolution also passed on-device.

No stable release has been published.
