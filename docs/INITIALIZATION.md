# Initialization, repair and recovery

All supported mutating CLI entry points share an interprocess lock in ~/.termux/gui. Check and SDK resolution do not create that lock or write resources.

Normal repair creates missing directories, TOML keys, built-in palettes, and compatible resources. Existing custom content is preserved. An owned Material pack with missing roles is completed using verified bundled bytes; invalid existing PNG files are reported rather than replaced. The live audit distinguishes missing, invalid, custom, and verified upstream bytes.

An interrupted icon staging directory is eligible for automatic publication only when its marker matches this project, all eleven PNGs match pinned hashes, the license matches, the expected file set is exact and the canonical target is absent. Incomplete, unknown, custom-migration and suspicious staging directories are preserved and reported. Do not manually delete them without inspection.

Missing Roboto license and provenance sidecars are recreated only when the existing font matches the pinned SHA-256 exactly. No custom font is relabeled.

Explicit selection repair:

~~~bash
termux-gui-config check --repair --fix-selections --json --offline
~~~

This may replace an unavailable selection with a validated alternative and creates backups of changed TOML files. Malformed configuration, unsupported schemas and conflicting resource directories still require manual intervention. Standard repair does not replace explicit selections. Dry run is a read-only check, not a complete prospective transaction plan.

File publication uses fsync and no-clobber hard links where available, or libc renameat2 with RENAME_NOREPLACE on Android. A missing or denied atomic primitive fails closed. Empty private unmarked installation directories left by a failed first initialization can be retried; nonempty unmarked directories are preserved. Staged directory publication and replacements also synchronize their parent directory. These operations target private Termux/Linux storage, not emulated shared storage. This is not a complete power-loss transactional filesystem.

The managed software lifecycle records current/previous release transitions in an owned journal before publication and replays interrupted transitions under its separate lock. Doctor reports pending transitions and unreferenced owned releases without modifying them. Uninstall removes owned software releases, not shared resources. Files left before ownership metadata was published are not automatically claimed or removed.
