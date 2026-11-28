# Frozen development scope

The existing M0–M8 milestone scope is frozen at user request. Complete only the previously planned work; defect fixes and validation belong to their existing milestones. Do not add milestones, feature work, or new implementation objectives.

| Milestone | Completion criteria and current status |
| --- | --- |
| M0 | Repository and packaging foundation; Linux acceptance passed. |
| M1 | Configuration resolution, provenance, schema and error model; core passed, final validation ongoing. |
| M2 | Four shared resource registries; core acceptance passed. |
| M3 | Conservative initialization, migration, repair, interrupted recovery; core recovery tests passed. |
| M4 | Verified resource acquisition, offline fallback, provenance; core tests passed. |
| M5 | Environment, managed install/update/rollback/uninstall and lifecycle recovery; Linux core acceptance passed, transaction recovery under validation. |
| M6 | Python/Bash/JSON, Go/Rust/JS/C bindings and consumer integration; Python/Bash/JSON/Go passed, remaining bindings and consumer validation outstanding. |
| M7 | Real non-root Android acceptance; disposable harness passed on Linux, physical device execution outstanding. |
| M8 | Security hardening, performance measurements, final schemas/documentation and release preparation; ongoing. |

Verified baseline: d460cfccca6c54c7feef1e74aa0388990b93dcc0, CI 46129931219, 35 Python tests on each of 3.11 and 3.13, three Go tests, package and portable device harness checks passed. Actual Android execution not yet performed.
