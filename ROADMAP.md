# Milestones and current status

- M0: initial acceptance passed on Linux (wheel/sdist built, wheel installed, CLI and regression tests ran on Python 3.11 and 3.13).
- M1: initial resolver with per-key provenance and generic app IDs tested; general schema and error model expansion outstanding.
- M2: all four resource families implemented; expanded CLI and public namespaces submitted for regression testing.
- M3: locked conservative bootstrap and legacy Material migration tested; interrupted-stage recovery and explicit invalid-selection policy need further tests.
- M4: verified bundled icon and Roboto fallback tested (18 tests on each Python version at 4e0da88); download failure, recovery and provenance edge cases outstanding.
- M5: shell integration and managed lifecycle end-to-end tests passed on Linux.
- M6: Python and JSON interface and TFSW guide implemented; non-Python bindings and consumer end-to-end smoke tests pending.
- M7: Android acceptance procedure documented, not executed.
- M8: release hardening, schemas, measurements and complete documentation pending.

Earlier CI run 46128736365 passed 14 tests on each version. Run 46128979474 passed 18 on each. These results apply only to the corresponding commits, not to untested subsequent changes.

## Recovery and integration checkpoint

- Owned missing Material roles and bundled font sidecars now recover without replacing existing user data.
- Live provenance distinguishes actual verified/custom/missing/invalid bytes.
- Explicit backed-up selection repair and verified complete icon-stage resumption are implemented and covered by regression tests.
- M6 Go snapshot library and installed consumer test added; Rust/JS/C dedicated bindings remain outstanding.
- M7 disposable-device smoke test added; actual Android execution still pending.
- CI run 46129874612 passed the expanded recovery suite and Go installed consumer integration. The newer device harness and output-bound regressions are submitted separately for validation.
