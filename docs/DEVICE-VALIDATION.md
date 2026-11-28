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
