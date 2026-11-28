# Generic integration contract (v1, development)

The namespace owner is jerrecode/termux-gui-config. Do not recreate its bootstrap in consumer repositories. Require Python 3.11+ only for the shared manager, not for unrelated renderers. On authorized installation, detect the manager (PATH and ~/.local/bin), install from a pinned revision when absent, then execute:

~~~bash
termux-gui-config check --repair --json --offline
~~~

Check the process exit status and parse stdout as JSON. Do not treat nonzero status as successful initialization. Use a user-visible warning for degraded or missing resources; retain consumer offline read-only fallback behavior where necessary.

At runtime, take a snapshot using:

~~~bash
termux-gui-config config resolve --app my-app --json
~~~

Use the effective palette, colors, icon pack, font_resource, filetypes and provenance. Do not rerun bootstrap or invoke the CLI for every filename lookup. Refresh the snapshot only when configuration changes. Go/Rust/JS applications can consume the same JSON via their standard process/JSON APIs. No dedicated bindings are required to begin integration.

Python applications should install the SDK in their own environment and use resolve(app_id="my-app"). Do not write app-specific defaults that pin inherited shared values. Rendering support for font files is backend-dependent.

## Go

A standard-library-only snapshot helper is available in [bindings/go](../bindings/go/README.md). It resolves once per refresh and exposes an in-memory suffix matcher. Alternatively, Use exec.Command("termux-gui-config", "config", "resolve", "--app", "my-app", "--json").Output(), check the error, then json.Unmarshal into the application's typed snapshot. Cache that snapshot in memory.

## Rust

Use std::process::Command::new("termux-gui-config").args(["config","resolve","--app","my-app","--json"]).output(), check status.success(), then deserialize stdout with serde_json or the application's existing JSON parser.

## AI coding-agent instructions

Treat this repository as the sole shared namespace owner. During installation, detect the CLI and run its explicit check/repair contract. During runtime, use read-only SDK/CLI resolution and per-app overrides, preserve user resources, distinguish requested from effective settings, and never duplicate shared palette/font/icon/bootstrap implementations. Do not remove consumer fallback resources before integration is verified.
