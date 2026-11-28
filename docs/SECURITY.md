# Security boundary

This is an on-demand same-UID Termux library, not a sandbox. Shared paths belong in private Termux storage; atomic no-clobber publication (hard links or libc renameat2 with RENAME_NOREPLACE), locks and symlinks are required for the supported mutation paths. Emulated storage is not a supported installation root. Do not use untrusted source checkouts for installation.

Read-only resolution does not download or write. Explicit bootstrap locks the shared namespace and uses no-clobber publication for new files. The directory alias for fonts is checked against the physical store. Invalid or incompatible existing files are preserved. Explicit selection edits use backups and verify the parsed result before replacement; complex TOML layouts require manual editing.

The bundled Material and Roboto assets have pinned provenance and hashes. A font file's SFNT directory is structurally checked, not fully audited for renderer vulnerabilities. PNG checks cover framing, dimensions and CRCs; material tinting additionally validates the decompressed raster. There is no guarantee against malicious same-UID processes or all concurrent external editors. Installation rollback restores software, not shared resource mutations.

Report security defects privately to the repository owner. No destructive shared-resource purge is provided.

Managed install and rollback verify the installed package files against the local wheel RECORD SHA-256 and size metadata. Doctor reports damaged active packages or pending pointer transitions. RECORD verification detects accidental corruption, not a hostile same-UID actor that can rewrite the metadata. The pointer journal is validated and replayed under the installation lock; it does not transactionally undo shared GUI resource changes.
