#!/usr/bin/env bash
set -Eeuo pipefail
mode="${1:-}"
if [[ -n "$mode" && "$mode" != "--install-dependencies" && "$mode" != "--offline" ]]; then
    printf '%s\n' 'Usage: check-dependencies.sh [--install-dependencies|--offline]' >&2
    exit 2
fi
if ! command -v python >/dev/null 2>&1; then
    if [[ "$mode" == "--install-dependencies" ]] && command -v pkg >/dev/null 2>&1; then
        pkg install python
    else
        printf '%s\n' 'Python 3.11+ required; in Termux run pkg install python.' >&2
        exit 6
    fi
fi
python -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 6)'
if ! python -m pip --version >/dev/null 2>&1; then
    if [[ "$mode" == "--install-dependencies" ]] && command -v pkg >/dev/null 2>&1; then
        pkg install python-pip
    else
        printf '%s\n' 'pip required for wheel installation.' >&2
        exit 6
    fi
fi
if [[ "$mode" == "--offline" ]]; then
    python -c 'import importlib.util as u; raise SystemExit(0 if all(u.find_spec(m) for m in ("setuptools","wheel")) else 6)' || {
        printf '%s\n' 'Offline building requires setuptools and wheel already installed.' >&2
        exit 6
    }
fi
printf '%s\n' 'Required dependencies available.' >&2
