# Language bindings

All bindings consume the same version-1 JSON snapshot from the installed manager. They do not bootstrap resources independently. Call the manager's check/repair contract at installation, then resolve and cache a snapshot at runtime.

- Go: standard library, typed snapshot and suffix matcher.
- Rust: serde/serde_json, typed snapshot and suffix matcher. Blocking startup call.
- Node.js 20+: standard library, async resolver with timeout, suffix matcher and TypeScript declarations.
- C/C++: POSIX bounded JSON transport, caller supplies a JSON parser and validates schema_version. Blocking startup call.

None of these bindings requires a native GUI dependency. The manager remains Python 3.11+. Bindings are development source, not separately published registry packages.
