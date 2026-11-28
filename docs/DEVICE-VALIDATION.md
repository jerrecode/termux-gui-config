# Device acceptance (not yet executed)

Run on a non-root Termux Android 15 or 16 device. First preserve existing user resources; use an isolated HOME for initial tests.

1. Verify Python 3.11+ and pip, build and install the wheel.
2. Run check and both repair JSON contracts; inspect status and exit codes.
3. Verify `readlink ~/.termux/gui/fonts` gives `../fonts` and compare the terminal font before/after.
4. Check palettes and icons, local Android font discovery, custom pack and palette preservation.
5. Repeat with airplane mode, verify no writes on read-only resolution and no changed resources on repeated repair.
6. Source the generated env fragment; verify a new Bash shell sees exports.
7. Validate TFSW rendering and its separate visibility/selection filters.
8. Update, rollback and uninstall; verify shared data survives.

Record device model, Android and Termux versions, commit, commands, outputs and failures. Linux CI is not a substitute.

## Automated disposable-device smoke test

After installing the managed CLI, run:

~~~bash
bash scripts/device-acceptance.sh
~~~

It uses a temporary HOME, preserves the real namespace and emits a JSON report. It exercises normal and offline repair, the physical font-directory link, nine palettes, idempotence, filename classification, terminal configuration preservation and environment activation. A run on desktop Linux is explicitly identified as portable only. The test does not simulate airplane mode, verify native widget rendering, or exercise the live user's existing resources. Those remain separate device acceptance steps.
