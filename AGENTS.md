# Agent instructions: Termux GUI Config

## Start here and scope

Read README.md, TODO.md, ROADMAP.md, docs/CONFIGURATION.md, docs/APPLICATION-INTEGRATION.md, docs/INITIALIZATION.md, docs/SECURITY.md, docs/DEVICE-VALIDATION.md and docs/RELEASE-0.1.1.md before modifying code. This repository is the independent owner of the shared Termux GUI configuration/resource namespace, not a GUI application. Python >=3.11, standard-library runtime, no mandatory native GUI binding. M0–M8 scope is frozen by owner direction; stable 0.1.1 has been published and physically validated within its documented scope. Work on concrete defects, necessary compatibility fixes, and outstanding existing acceptance only. Do not create new milestones, features or releases just because downstream VidSem is evolving.

Current evidence (2026-11-30): source baseline 05da655f6d7911075b0a14296a19c0d412af1446; published v0.1.1 immutable cb04f3f9b988322d07fde7b57eca3cb1d5975bb3. Wheel SHA256 d4ef4ab8dc1dc9cce508317b80d3b65fefe59e8172e12e0c8cc6f5e5869f8919, sdist c13da3f7acb83ecb72de10e252d9a539bc74856f0b499740e61862923dbf1396. Owner Android16/aarch64/Python3.14.10 verified 12 lifecycle checks on functional candidate, actual published wheel/sdist and isolated manager/consumer, seven repair stages, 36 owned files per release, production update. Native consumer visuals, Android15, actual disconnected airplane-mode and source-wide licensing remain distinct evidence gaps; downstream later integration evidence in their repos is scoped, not full GUI acceptance. No repeat of passed unchanged tests without reason.

## Ownership and dependency graph

This repository owns ~/.termux/gui and its canonical palettes, icons, filetype catalogue and font-resource references; ~/.termux/gui/fonts is relative symlink ../fonts to ~/.termux/fonts. Terminal font/settings independent, never mutate. Consumers:
- https://github.com/jerrecode/termux-fswidgets (stable v0.2.0, requires exact 0.1.1).
- https://github.com/jerrecode/termux-vidsem (development, consumes both pinned SDKs).
Read their AGENTS.md, integration docs and public interface only when relevant to a consumer defect. No reverse runtime dependency on either. No app-specific file manager, thumbnail, annotation, person or training functionality here. Provide shared resource schema and read-only resolution; consumers own layout/rendering and their own configuration. Do not duplicate shared resources in consumers or change their pins without separate compatibility evidence and explicit scope.

## Implementation map

Package src/termux_gui_config. Public exports: resolve, Snapshot, check, initialize, repair. resolution.py effective snapshot and precedence/provenance; paths.py HOME/XDG and isolated context; appearance.py palettes/selection; icons.py pack and role resolution; fonts.py requested/effective resource and fallback; filetypes.py catalogue/compound extensions/filter compiler; bootstrap.py conservative init/repair; publication.py no-replace file creation; verification.py resource/package verification; lifecycle.py managed software transactions/recovery; environment.py shell/env integration; diagnostics.py/errors.py status contract; cli.py/__main__.py CLI termux-gui-config/tgc. Bundled defaults, JSON schemas, and language bindings Go/Rust/JS/C must remain consistent. See source and docs for exact signatures, not invented methods. Keep Python SDK and snapshot schema v1 backwards-compatible unless explicit version migration with consumer review.

## Configuration contract

Read-only runtime resolve(app_id=...) once per effective configuration change; never initialize or invoke CLI per filename. Canonical HOME shared namespace; XDG config/data/state/cache for owned files, relative XDG values fall back to absolute defaults; explicit SDK home isolation ignores ambient XDG. Shared default -> legacy tfsw dir -> canonical app config.toml/appearance.toml/fonts.toml in order -> explicit config -> caller override. Omitted keys inherit, per-key scalar and category list replacement, unrelated keys ignored. Dedicated discovered fonts.toml affects fonts only; [fonts].default wins over [appearance].font inside same file. Preserve legacy browser.icon_pack, tfsw alias and material-tfsw compatibility. Requested and effective values/provenance separate; invalid explicit selections preserved unless authorized repair/select with backup. Native arbitrary font loading not established; system fallback not a defect in resource resolution. System palette graphite, not Android dynamic colors. File filters extension-based (compound/case-insensitive), type/suffix union with legacy suffix intersection; empty restriction semantics documented, not MIME detection.

## Safety and lifecycle

check is read-only; explicit check --repair may fill missing infrastructure, report conflicts, never overwrite custom resources. No global package upgrades, unauthorized networking, root, terminal config edits, destructive reset, or deletion of shared data. Conservative text-preserving TOML edits or refuse, backup explicit selections, verify content digests and bundled provenance, no untrusted executable downloads. Publication must fail closed on no-replace unavailable; Android Python may lack os.link, use existing verified libc fallback where supported. Managed CLI private software tree separate from SDK in actual consumer interpreter; Python -I ignores user-site/PYTHONPATH. Never bypass package manager protections. Uninstall removes owned software/shell block only; shared resources preserved. No license/visibility changes or third-party distribution authorization.

## Development, evidence and handoff

From exact clean checkout:
```sh
git status --short
git rev-parse HEAD
bash scripts/test.sh
bash build.sh
```
Use scripts/verify-distributions.py per released docs for actual wheel/sdist, independent installed manager/consumer; scripts/device-acceptance.sh and scripts/device-lifecycle-acceptance.sh use disposable HOME; scripts/benchmark.py for measured performance. Review .github/workflows/tests.yml and existing language bindings tests. Do not start paid hosted workflows unnecessarily (owner spending limit); distinguish host/CI/physical evidence. On Android use actual supported Termux and authorized isolated setup; no writes to live resources for tests. Native rendering is consumer responsibility. For new defect: reproduce focused failing test, minimal fix, run impacted and full relevant suite, document evidence and exact revision in ROADMAP/DEVICE-VALIDATION, update TODO. Never promote stable without actual owner-authorized verified release; immutable tags/artifacts.

Every iteration verify branch/head/dirty state and latest release before action, review dependencies and existing evidence, resume first concrete open item. If interrupted inspect Git refs and artifacts before retry; use non-force commit/ref update, verify remote head, preserve concurrent work. If checkout/network/device missing, report exact blocker, use authorized connector or isolated exact-source tests only with honest limits. No fabricated test results, future promises, secrets/private data. Provide minimal necessary commands; no repetitive device test loops.
