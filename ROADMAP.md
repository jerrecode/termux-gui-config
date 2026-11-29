# Frozen development scope

The existing M0–M8 milestone scope is frozen at user request. Complete only the previously planned work; defect fixes and validation belong to their existing milestones. Do not add milestones, feature work, or new implementation objectives.

| Milestone | Completion criteria and current status |
| --- | --- |
| M0 | Repository and packaging foundation; Linux acceptance passed. |
| M1 | Configuration resolution, provenance, schema and error model; core resolution and versioned snapshot schema passed. |
| M2 | Four shared resource registries; core acceptance passed. |
| M3 | Conservative initialization, migration, repair, interrupted recovery; core recovery tests passed. |
| M4 | Verified resource acquisition, offline fallback, provenance; core tests passed. |
| M5 | Environment, managed install/update/rollback/uninstall and lifecycle recovery; Linux lifecycle and transaction recovery tests passed; full disposable lifecycle also passed on Android 16. |
| M6 | Python/Bash/JSON, Go/Rust/JS/C bindings and consumer integration; Python/Bash/JSON/Go/Rust/JS/C integration passed; TFSW subprocess contract passed, named consumer snapshots resolved on Android; full consumer GUI execution not yet demonstrated. |
| M7 | Real non-root Android acceptance; managed install, both disposable harnesses, resource preservation, fresh Bash startup, update, rollback, uninstall and live doctor passed on Android 16/aarch64/Python 3.14.10. Disconnected operation confirmation and consumer rendering evidence remain. |
| M8 | Security hardening, performance measurements, final schemas/documentation and release preparation; portable benchmarks, package integrity checks, development artifacts and docs implemented; first release authorized by the owner with outstanding evidence and source-license limitations explicitly disclosed. |

Verified baseline: d460cfccca6c54c7feef1e74aa0388990b93dcc0, CI 46129931219, 35 Python tests on each of 3.11 and 3.13, three Go tests, package and portable device harness checks passed. Actual Android execution not yet performed.

Verified implementation: 4547f9cfd9ad700d91e09aede2da8586d5152be6, CI 46130461613 (39 Python tests per version, Go 3, Node 2, Rust 2 and C integration; all jobs passed). CLI error-category completion is included in the subsequent revision. No new milestones or tasks authorized.

Physical Android acceptance evidence: revision 021770ff3055875f12dc0e26127604d15ee35fba passed the user-run install, disposable smoke test and live doctor on Android 16 with Python 3.14.10. See [device validation](docs/DEVICE-VALIDATION.md) for exact coverage and remaining existing acceptance criteria. No scope expansion.

Additional physical evidence: live offline repair and generic app snapshot resolution passed without diagnostics. The disposable lifecycle acceptance harness covers the remaining already-planned resource preservation and lifecycle checks; actual execution passed at 7619272.

Verified physical lifecycle and regression baseline: 76192722ba70593aa34ad497e53879b182c4dce4, CI 46131987454, 48 Python tests per version (3.11/3.13/3.14), both device harnesses, all language integrations passed. User-run Android lifecycle acceptance reports all ten checks passed. No additional scope authorized.

Release authorization: 0.1.0 requested by the owner after production Android update and doctor passed (current and previous release integrity both verified, 36 files each). Release packaging is gated on the full CI suite. No remaining evidence gap is represented as a passed test, and no source-wide license is granted by this release. Scope stays frozen.

Maintenance evidence (2026-11-29): the exact font-resolution candidate
9d0a84208c3ca95e99c542a45b26d61bee9c1031 passed twelve disposable lifecycle
checks on Android 16/aarch64/Python 3.14.10 and both exact-revision CI runs.
VidSem's reviewed v0.1.0 isolated import and component rendering evidence
are recorded separately from full consumer acceptance. Remaining evidence
gaps and the owner's source-license decision remain visible; no new scope.

Stable maintenance v0.1.1 (cb04f3f9b988322d07fde7b57eca3cb1d5975bb3)
was published after successful [release CI](https://github.com/jerrecode/termux-gui-config/actions/runs/46273367245).
Owner's subsequent physical Termux transcript verifies the production managed
update, seven resource stages, current/previous release integrity and the
actual published wheel/sdist with 36 files and independent isolated SDK
installation. See [device validation](docs/DEVICE-VALIDATION.md). The frozen
scope is unchanged; no further implementation justified by these results.
Android 15, physical network-disconnection confirmation, full actual consumer
visual/filter acceptance and source licensing remain separate evidence gaps.
