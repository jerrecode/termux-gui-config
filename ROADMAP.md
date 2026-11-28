# Frozen development scope

The existing M0–M8 milestone scope is frozen at user request. Complete only the previously planned work; defect fixes and validation belong to their existing milestones. Do not add milestones, feature work, or new implementation objectives.

| Milestone | Completion criteria and current status |
| --- | --- |
| M0 | Repository and packaging foundation; Linux acceptance passed. |
| M1 | Configuration resolution, provenance, schema and error model; core resolution and versioned snapshot schema passed. |
| M2 | Four shared resource registries; core acceptance passed. |
| M3 | Conservative initialization, migration, repair, interrupted recovery; core recovery tests passed. |
| M4 | Verified resource acquisition, offline fallback, provenance; core tests passed. |
| M5 | Environment, managed install/update/rollback/uninstall and lifecycle recovery; Linux lifecycle and transaction recovery tests passed. |
| M6 | Python/Bash/JSON, Go/Rust/JS/C bindings and consumer integration; Python/Bash/JSON/Go/Rust/JS/C integration passed; TFSW subprocess contract passed, full consumer GUI execution pending device acceptance. |
| M7 | Real non-root Android acceptance; disposable harness passed on Linux, physical device execution outstanding. |
| M8 | Security hardening, performance measurements, final schemas/documentation and release preparation; portable benchmarks, package integrity checks, development artifacts and docs implemented; stable release remains gated on M7. |

Verified baseline: d460cfccca6c54c7feef1e74aa0388990b93dcc0, CI 46129931219, 35 Python tests on each of 3.11 and 3.13, three Go tests, package and portable device harness checks passed. Actual Android execution not yet performed.

Verified implementation: 4547f9cfd9ad700d91e09aede2da8586d5152be6, CI 46130461613 (39 Python tests per version, Go 3, Node 2, Rust 2 and C integration; all jobs passed). CLI error-category completion is included in the subsequent revision. No new milestones or tasks authorized.
