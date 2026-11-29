# Device acceptance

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


## Physical Android result: 2026-11-28

Source revision: `021770ff3055875f12dc0e26127604d15ee35fba`.
Distribution: `0.1.0.dev0`.

Evidence: user-supplied terminal output from a physical non-root Termux environment, Android 16, aarch64, Python 3.14.10. The exact device model and Termux app version were not included in the supplied terminal output.

| Existing acceptance criterion | Result |
| --- | --- |
| Build wheel and managed install on Android | Pass |
| Recover empty installation store from previous failed install | Pass |
| Android without Python os.link | Pass |
| Disposable HOME smoke test, actual_termux=true | Pass |
| Fresh read-only check | Pass |
| Normal and offline repair | Pass |
| Canonical fonts -> ../fonts alias | Pass |
| Nine palettes | Pass |
| Eleven Material PNG roles | Pass, verified upstream |
| Repeated repair idempotence | Pass |
| Filename classification | Pass |
| Terminal configuration preservation (disposable sentinel files) | Pass |
| Shell environment activation | Pass |
| Doctor on actual installation | Pass, exit_code=0 |
| Existing local FiraCode font discovered and selected | Pass |
| Installed package integrity | Pass, 36 files checked |
| Both CLI launchers | Pass |
| Installation transaction state | Clean, no pending transaction |

The first attempt at revision ebeeb077 failed at os.link, which is absent on this Python build. The corrected revision uses atomic libc renameat2 with RENAME_NOREPLACE and successfully recovered the empty installation directory. No deletion or Python downgrade was needed.

Optional build and tomlkit modules were absent; pip, setuptools, wheel and termuxgui were present. Native arbitrary font-file selection is not established, so the reported native effective font remains system.

The disposable harness and live installation are verified on Android. Airplane-mode execution, explicit custom-resource and terminal-font preservation checks, fresh Bash startup, full consumer GUI rendering/filter acceptance, and managed update/rollback/uninstall on the physical device have not yet been demonstrated by the supplied transcript. Linux lifecycle and integration tests remain separate evidence.


### Additional physical-device evidence

The user subsequently ran the live `check --repair --json --offline` contract successfully (exit 0, all seven stages OK), and `config resolve --app APPLICATION_ID --json` returned a version-1 snapshot with no diagnostics, nine-palette infrastructure, 36 semantic colors, 13 filetype categories and shared FiraCode font provenance. This confirms the generic application-resolution contract on Android; it is not evidence of an actual consumer rendering session or airplane mode.

For the remaining existing custom-resource, fresh Bash and lifecycle criteria, run:

~~~bash
bash scripts/device-lifecycle-acceptance.sh
~~~

The script copies source code into a private temporary directory, uses a separate HOME and offline installation, and performs install, update, rollback and uninstall on that disposable installation. It does not uninstall or modify the live manager. It requires the already installed pip/setuptools/wheel build dependencies. It tests valid custom palette and icon selection, terminal font and configuration preservation, fresh Bash startup and shared-resource preservation across lifecycle operations. Physical airplane mode and consumer GUI rendering remain separate checks.

### Follow-up result

Both named consumers (termux-fswidgets and termux-vidsem) resolved the same shared snapshot with empty diagnostics on the physical device. The first disposable lifecycle attempt failed its strict resource-preservation assertion; the same failure occurred on all three Linux Python versions in CI 46131743974. Root cause identified in font initialization: when a local terminal seed equals the pinned Roboto bytes, the first copy did not create the matching provenance sidecars until the next repair. The correction publishes them during the initial copy and retains the full preservation assertion, now with added/removed/changed file diagnostics. This must pass before recording lifecycle acceptance. The latest live offline repair and TFSW resolution passed; airplane-mode status was not independently supplied.


### Physical lifecycle acceptance: passed

User-supplied terminal report from Android 16, aarch64, Python 3.14.10 at revision `76192722ba70593aa34ad497e53879b182c4dce4`: `ok=true`, `actual_termux=true`. All ten checks passed:

- Offline managed install
- Custom palette preservation
- Custom icon pack preservation
- Terminal font and settings preservation
- Fresh Bash startup
- Offline update
- Rollback
- Release integrity
- Uninstall
- Shared resource preservation

The previously failing first-copy font provenance scenario is resolved. Linux CI [46131987454](https://github.com/jerrecode/termux-gui-config/actions/runs/46131987454) independently passed 48 Python tests on each of 3.11, 3.13 and 3.14, both device harnesses on each version, Go (3), Rust (2), JavaScript (2) and C integration. The user's production manager was not uninstalled or updated by the disposable harness.

Core physical installation, resource preservation and lifecycle acceptance are now verified. Remaining evidence gaps in the frozen plan: confirmation of airplane mode with Wi-Fi disabled, and actual consumer GUI rendering/visibility and selection-filter behavior. The project-wide license remains an owner decision. The first release is authorized with these limitations disclosed.

### Production update acceptance

User-supplied terminal output confirms successful production update at source revision `0aea703163b97b34ace4763962665de7a7a3b813`, including live repair, new release activation, previous release retention, both launchers present, integrity verification of 36 files in each release, no pending transaction and doctor exit 0. These results apply to the tested development implementation carried into 0.1.0; the version-only release metadata change is validated separately by CI.

### Installed TFSW integration evidence: 2026-11-28

User-supplied physical Termux output at TFSW revision `dbbff5adb4f3a387f02beeb5c0cb47cc8c755ec6` with the exact released SDK revision `4763b07919be8a547e782a1982017b2b2d5f570c`, Python 3.14.10, termuxgui 0.1.6, native plugin protocol 7:

- All seven SDK repair stages passed, exit 0; SDK version 0.1.0, no integration diagnostics.
- Nine palettes, eleven verified icon roles and thirteen filename categories were reported. OLED blue and Material Design resolved. The FiraCode Bold file was available; native rendering correctly reported system font.
- GUI handshake passed. Picker accepted file selections at earlier consumer revisions with the same SDK pin; the latest native geometry probe returned a cancelled result.
- Actual portrait layout at density 2.625: content 1012 x 2193 px, browser 1012 x 1650 px (75.2% height), header/path/navigation/footer each 126 px. This verifies the corrected consumer geometry in the measured portrait state, not rotation or visual color/font fidelity.
- Installed consumer suite: 195 executed, 194 passed, one error in test_hardlink_fallback because Android Python lacks os.link. Native layout, session, filter and shared-config tests passed. The error is in consumer copy-publication coverage, not the SDK's already-verified Android publication implementation.

Native visual and interactive filter acceptance, fully disconnected airplane mode, and the full consumer release gate remain open. At this historical checkpoint the development font-override correction had not yet been tested on-device; see the subsequent acceptance records.

### Development font-override acceptance procedure (historical)

The disposable `scripts/device-lifecycle-acceptance.sh` now also creates independent TFSW and VidSem application fixtures, validates legacy and explicit font precedence, checks that a dedicated application font file cannot override the palette, and compares fixture hashes before and after resolution, update, rollback and uninstall. Use a checkout of `fix/application-font-overrides`; the script builds the candidate in a temporary HOME and does not activate it in the real installation. The existing ten lifecycle checks remain mandatory. Record the exact revision and report the two additional checks separately from previous v0.1.0 device evidence.

### Exact maintenance-candidate Android acceptance: PASS

Owner-supplied transcript (2026-11-28) records the verified detached source
`9d0a84208c3ca95e99c542a45b26d61bee9c1031`, Android-16-aarch64-64bit-ELF,
Python 3.14.10, `ok=true`, `actual_termux=true`. All twelve disposable
lifecycle checks passed: offline managed install, custom palette and icon
preservation, terminal font/settings preservation, fresh Bash startup,
offline update, rollback, release integrity, uninstall, shared resource
preservation, application font precedence/isolation and application config
preservation across lifecycle. Exact-revision CI runs
[46168093174](https://github.com/jerrecode/termux-gui-config/actions/runs/46168093174)
and [46168109752](https://github.com/jerrecode/termux-gui-config/actions/runs/46168109752)
completed successfully. This is acceptance of the functional correction,
not a test of a subsequently versioned release artifact.

### Downstream evidence reviewed 2026-11-29

- TFSW dbbff5a: installed SDK v0.1.0 and resource repair, GUI handshake,
  named appearance and measured portrait allocation passed; 194/195 installed
  tests passed. The downstream [copy-publication defect](https://github.com/jerrecode/termux-fswidgets/issues/1)
  remains open. Complete visual/filter acceptance is not established.
- VidSem d936967: its integration documentation and adapter record the
  separately installed v0.1.0 wheel (SHA-256
  f0bf7a2c67c0652347f6a0d74576c10909bca98e75468d3a07430adde17e7432),
  isolated SDK import, shared resource repair and resolved appearance.
  Owner reports native shared-memory visual acceptance, touch/rendering and
  196/196 native engine tests at 32244de and 8/8 real-video annotation tests at
  f97eba9. These are consumer component observations at the indicated
  revisions, not full GUI acceptance or evidence against SDK 0.1.1.
  The consumer's native renderer uses existing semantic color tokens.
- Android 15, physically disconnected airplane mode with Wi-Fi disabled,
  complete consumer graphical appearance and interactive filter validation
  remain unverified. Do not equate a snapshot or handshake with rendered pixels.

### Published v0.1.1 physical distribution and production update: PASS (2026-11-29)

Owner-supplied Termux transcript identifies the exact stable source
`cb04f3f9b988322d07fde7b57eca3cb1d5975bb3`, Python 3.14.10 and Android/aarch64
(kernel 6.1.162-android14-11; kernel branch name is not the Android OS version).
The preceding device lifecycle report identified Android 16.

- Production checkout fast-forwarded to the stable tag; managed offline update
  built and activated 0.1.1. Doctor and explicit offline repair returned 0,
  all seven resource stages OK, current and previous releases each verified
  36 files, both launchers present, no pending transaction. Existing OLED Blue,
  Material Design and FiraCode Bold selections remained available.
- The local source-built wheel digest differed from the published wheel;
  reproducible byte-identical builds are not claimed. The published wheel
  was separately downloaded and checked against the pinned manifest.
- Downloaded SHA256SUMS and both distributions passed SHA-256 verification.
  Running the released scripts/verify-distributions.py against these assets
  on physical Termux returned ok=true, version=0.1.1,
  package_files_verified=36, isolated_manager_and_consumer=passed,
  native_gui_rendering=not tested. The wheel digest was
  d4ef4ab8dc1dc9cce508317b80d3b65fefe59e8172e12e0c8cc6f5e5869f8919;
  sdist digest c13da3f7acb83ecb72de10e252d9a539bc74856f0b499740e61862923dbf1396.
  This completes physical acceptance of the published SDK distribution,
  including independent installed environments, isolated imports, per-app
  snapshots, shared tokens, classification/filter contracts and read-only
  preservation tested by that script. It does not execute consumer GUIs.
- The production FSWidgets snapshot output was truncated in the transcript;
  the production VidSem snapshot was not shown. The independent installed
  named-consumer fixtures did pass. Actual downstream application migration
  is not established by this test.
- An optional live consumer wheel install stopped before any mutation because
  CONSUMER_PYTHON was unset. This is the intentional interpreter guard, not
  an SDK failure; do not bypass consumer version checks or upgrade active
  environments independently of their reviewed dependency migration.

The transcript labels the test disconnected, but does not explicitly confirm
that airplane mode was enabled and Wi-Fi disabled. Offline local installation
is verified; physical network disconnection remains unconfirmed. Android 15,
complete actual consumer visual/interactive filtering acceptance and the
owner's source-license decision remain outstanding. No new release required
by these results. Published tags and artifacts remain immutable.
