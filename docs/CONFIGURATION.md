# Configuration v1

Default HOME paths are fixed; XDG config, data, state and cache roots are used for project-owned locations. Relative XDG environment values fall back to standard absolute defaults. An explicit SDK home argument creates an isolated path context and intentionally ignores ambient XDG variables.

Shared appearance accepts palette and icon_pack; shared fonts accepts default. Application appearance also accepts font. The resolver recognizes the old TFSW browser.icon_pack key and tfsw config directory. Unrelated application keys are ignored. Version 1 supports per-key scalar inheritance and per-category list replacement, not unrestricted arbitrary-table merging. Unknown schema versions fail without mutation.

The requested values and their source paths appear in requested and provenance. Effective values may use bundled colors, another available pack or system font when a selection is invalid. The system palette is graphite. Explicit invalid selections are not automatically rewritten. Use palettes/icons/fonts select to persist a validated replacement with a backup. Complex TOML layouts are refused when a safe text-preserving edit cannot be proved.

Filename filters union requested types and suffixes; a nonempty legacy suffix list intersects the result. Empty type and suffix lists mean unrestricted; an empty category list disables that category. Matching is case-insensitive by suffix, supports compounds, and is not MIME inspection.
