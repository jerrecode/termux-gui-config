# Generic integration contract (schema v1)

The namespace owner is jerrecode/termux-gui-config. Do not recreate its bootstrap in consumer repositories. The shared manager and Python SDK require Python 3.11+; unrelated renderers need not use Python. On authorized installation, detect the manager (PATH and ~/.local/bin), install from a pinned revision when absent, then execute:

~~~bash
termux-gui-config check --repair --json --offline
~~~

Check the process exit status and parse stdout as JSON. Do not treat nonzero status as successful initialization. Use a user-visible warning for degraded or missing resources; retain consumer offline read-only fallback behavior where necessary.

At runtime, take a snapshot using:

~~~bash
termux-gui-config config resolve --app my-app --json
~~~

Use the effective palette, colors, icon pack, font_resource, filetypes and provenance. Do not rerun bootstrap or invoke the CLI for every filename lookup. Refresh the snapshot only when configuration changes. Go/Rust/JS/C applications can use the [dedicated snapshot bindings](../bindings/README.md) or their own process/JSON APIs.

## Manager, SDK and rendering are independent

1. Install the managed CLI from a reviewed immutable release checkout; this
   installs its private software tree, not an importable module in every interpreter.
2. Explicitly initialize/repair shared resources using the CLI above (or
   `check(repair=True, offline=True)` in an authorized setup transaction).
3. Install the reviewed SDK wheel into the **actual consumer interpreter**,
   preferably its staged virtual environment. No global installation is required.
4. Resolve one read-only snapshot with the application's ID. Do not pin inherited
   defaults in local config files or duplicate central resources.
5. Render with the consumer's actual GUI backend. A successful import, snapshot
   or connection probe does not establish native visual acceptance.

### Exact wheel installation and diagnostics

The following known published v0.1.0 example demonstrates the mechanism;
use the reviewed version and digest from the applicable release notes for
a newer release. The v0.1.0 app-font omission requires the documented adapter.
Download the asset with GitHub CLI into a disposable directory (authenticate
first if needed), or transfer the reviewed wheel from another device for offline
installation. Check a trusted pinned digest, not just a checksum downloaded
from the same unreviewed source.

```bash
(
    set -Eeuo pipefail
    # Set this to the exact interpreter that launches the application.
    PYTHON="${CONSUMER_PYTHON:-$(command -v python)}"
    VERSION=0.1.0
    wheel="termux_gui_config-${VERSION}-py3-none-any.whl"
    digest=f0bf7a2c67c0652347f6a0d74576c10909bca98e75468d3a07430adde17e7432
    tmp="$(mktemp -d)"
    trap 'rm -rf -- "$tmp"' EXIT
    gh release download "v$VERSION" --repo jerrecode/termux-gui-config --pattern "$wheel" --dir "$tmp"
    printf '%s  %s\n' "$digest" "$tmp/$wheel" | sha256sum --check --strict
    "$PYTHON" -m pip install --no-index --no-deps "$tmp/$wheel"
    "$PYTHON" -I -B -c 'import sys, importlib.metadata as m, termux_gui_config as c; assert c.__version__ == m.version("termux-gui-config") == sys.argv[1]; print(sys.executable, c.__version__, c.__file__)' "$VERSION"
)
```

For an offline wheel already in a local directory, omit the download and
verify the same pinned SHA-256 before the same pip command. Do not use
`--user`, PYTHONPATH, or shell activation as a substitute for installation:
Python `-I` ignores user-site and PYTHONPATH. Do not upgrade pip or unrelated
dependencies. If the interpreter is externally managed or pip refuses,
use the application's supported staged environment; do not bypass its
package protection. In Termux, use the pip supplied by the supported
interpreter. A native managed application may use the main Termux interpreter
by design; modifying it requires the owner's explicit setup decision.

Pin `termux-gui-config==0.1.0` (or the independently reviewed newer stable
version) in Python dependency metadata and record the immutable upstream
revision and wheel digest separately. Install the wheel locally; do not assume
PyPI availability. A missing or mismatched SDK must block the affected GUI
integration with an actionable diagnostic. Do not implicitly upgrade a live app.

Independent checks, without repair:

```bash
termux-gui-config --version
termux-gui-config doctor --json
"$CONSUMER_PYTHON" -I -B -c 'import sys, termux_gui_config as c; print(sys.executable, c.__version__, c.__file__); print(c.resolve(app_id="termux-vidsem").diagnostics)'
```

Set CONSUMER_PYTHON to the exact absolute interpreter path first. CLI health
and SDK availability/version are separate. A CLI may be healthy while
the consumer import fails; conversely the SDK can resolve existing shared
resources without the CLI being on PATH. Report both versions and the actual
module path. An application should validate its reviewed SDK version before
using the snapshot. A manager mismatch is not automatically a broken SDK;
check its resource/schema compatibility separately. Neither pip uninstall
nor consumer uninstall may purge shared resources.

Use `snapshot.font_resource` to distinguish requested, effective resource,
availability, resolved_path, native_effective, native_custom_font_supported
and fallback reasons. A capable custom renderer may use resolved_path; native
arbitrary font-file support remains unestablished. No copy of fonts or icons
into a consumer configuration directory is needed.

The Python API and CLI/JSON snapshots are schema v1. Bash integrations use
the CLI exit status and JSON stdout. Existing Go, Rust, JavaScript/TypeScript,
and C/C++ bindings use the same snapshot contract; no new binding or
dependency system is required.

## Go

A standard-library-only snapshot helper is available in [bindings/go](../bindings/go/README.md). It resolves once per refresh and exposes an in-memory suffix matcher. Alternatively, use exec.Command("termux-gui-config", "config", "resolve", "--app", "my-app", "--json").Output(), check the error, then json.Unmarshal into the application's typed snapshot. Cache that snapshot in memory.

## Rust

Use std::process::Command::new("termux-gui-config").args(["config","resolve","--app","my-app","--json"]).output(), check status.success(), then deserialize stdout with serde_json or the application's existing JSON parser.

## AI coding-agent instructions

Treat this repository as the sole shared namespace owner. During installation, detect the CLI and run its explicit check/repair contract. During runtime, use read-only SDK/CLI resolution and per-app overrides, preserve user resources, distinguish requested from effective settings, and never duplicate shared palette/font/icon/bootstrap implementations. Do not remove consumer fallback resources before integration is verified.
