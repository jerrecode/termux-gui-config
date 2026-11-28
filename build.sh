#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
command -v python >/dev/null 2>&1 || exit 6
python -c 'import importlib.util,sys; sys.exit(0 if importlib.util.find_spec("build") else 6)' || { printf "%s\n" "Python build module required." >&2; exit 6; }
python -m build "$@" || exit 4
