#!/usr/bin/env bash
set -Eeuo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
args=()
mode=""
dry_run=false
offline=false
for arg in "$@"; do
    case "$arg" in
        --install-dependencies) mode="--install-dependencies" ;;
        --no-install-dependencies) mode="" ;;
        --offline) offline=true; args+=("$arg") ;;
        --dry-run) dry_run=true; args+=("$arg") ;;
        *) args+=("$arg") ;;
    esac
done
if "$offline"; then mode="--offline"; fi
if ! "$dry_run"; then
    bash "$root/scripts/check-dependencies.sh" "$mode"
fi
export PYTHONPATH="$root/src${PYTHONPATH:+:$PYTHONPATH}"
exec python -m termux_gui_config.lifecycle install --source "$root" "${args[@]}"
